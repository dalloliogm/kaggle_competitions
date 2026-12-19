"""Plain-torch tabular survival nets (Kaggle ships torch; no scikit-survival, no PyHealth install needed).

Ideas and the Cox loss are adapted from PyHealth 2.2.0 (https://github.com/sunlabuiuc/PyHealth, MIT License):
  * ``cox_partial_llk_loss``   <- pyhealth/models/deepcoxph.py (Shujie Chen, Sheng Cheng), logcumsumexp + Breslow tie groups. Copied with minor edits.
  * ``deep_cox``               <- DeepCoxPH architecture: MLP without a final bias, trained on the Cox partial likelihood.
  * ``deephit_sr``             <- pyhealth/models/deephit.py (Bin Yang): joint softmax over time bins (+ event-free tail), discrete likelihood
                                  where censored subjects contribute the remaining mass, plus the exponential ranking penalty over comparable pairs.
                                  Reduced to a single risk and a plain MLP (no dataset/embedding pipeline).
Original papers: Nagpal et al. 2022 (auton-survival), Lee et al. AAAI 2018 (DeepHit).

Every model: f(Xtr, t, e, Xva, seed=0) -> risk score (higher = progresses sooner), same contract as models_safe.MODELS.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import Tensor, nn

from models_safe import _prep

torch.set_num_threads(max(1, min(4, torch.get_num_threads())))


def cox_partial_llk_loss(log_risk: Tensor, times: Tensor, events: Tensor) -> Tensor:
    """Negative Cox partial log-likelihood with Breslow ties, mean over events. (PyHealth, MIT)"""
    order = torch.argsort(times, descending=True)
    log_risk, times, events = log_risk[order], times[order], events[order]
    log_cumhaz = torch.logcumsumexp(log_risk, dim=0)
    _, counts = torch.unique_consecutive(times, return_counts=True)
    group_end = torch.cumsum(counts, dim=0) - 1
    log_risk_set = log_cumhaz[torch.repeat_interleave(group_end, counts)]
    return -((log_risk - log_risk_set) * events).sum() / events.sum().clamp_min(1)


def _mlp(inp: int, hidden: tuple[int, ...], dropout: float, out: int, bias_last: bool = True) -> nn.Sequential:
    layers, prev = [], inp
    for h in hidden:
        layers += [nn.Linear(prev, h), nn.ReLU(), nn.Dropout(dropout)]
        prev = h
    layers.append(nn.Linear(prev, out, bias=bias_last))
    return nn.Sequential(*layers)


def _fit(net, loss_fn, Z, epochs, lr, wd, seed):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=wd)
    for _ in range(epochs):
        net.train(); opt.zero_grad(); loss = loss_fn(net(Z)); loss.backward(); opt.step()
    net.eval()
    return net


def deep_cox(Xtr, t, e, Xva, seed=0, hidden=(16,), dropout=0.5, wd=1e-1, lr=1e-3, epochs=40, n_ens=5):
    Z, Zv = _prep(Xtr, Xva)
    Zt, Zvt = torch.tensor(Z, dtype=torch.float32), torch.tensor(Zv, dtype=torch.float32)
    tt, ee = torch.tensor(t, dtype=torch.float32), torch.tensor(e, dtype=torch.float32)
    preds = []
    for k in range(n_ens):
        torch.manual_seed(seed * 100 + k)
        net = _mlp(Z.shape[1], hidden, dropout, 1, bias_last=False)             # DeepCoxPH: no final bias
        _fit(net, lambda out: cox_partial_llk_loss(out.squeeze(-1), tt, ee), Zt, epochs, lr, wd, seed)
        with torch.no_grad():
            preds.append(net(Zvt).squeeze(-1).numpy())
    return np.mean(preds, axis=0)


def deephit_sr(Xtr, t, e, Xva, seed=0, n_bins=12, hidden=(16,), dropout=0.5, wd=1e-1, lr=3e-3, epochs=30, sigma=0.5, alpha=0.8, n_ens=5):
    """Single-risk DeepHit: softmax over n_bins event-time bins + one event-free tail category; risk = sum of the cumulative incidence curve."""
    Z, Zv = _prep(Xtr, Xva)
    Zt, Zvt = torch.tensor(Z, dtype=torch.float32), torch.tensor(Zv, dtype=torch.float32)
    edges = np.unique(np.quantile(t[e == 1], np.linspace(0, 1, n_bins + 1)[1:-1]))          # interior edges from train event times only
    K = len(edges) + 1
    b = torch.tensor(np.searchsorted(edges, t, side="right"), dtype=torch.long)             # bin of observed time, 0..K-1
    tt, ev = torch.tensor(t, dtype=torch.float32), torch.tensor(e, dtype=torch.float32)
    later = (tt[None, :] > tt[:, None]) & (b[None, :] > b[:, None]) & (ev[:, None] == 1)    # comparable pairs: i event, j still at risk later
    ar = torch.arange(K + 1)
    remaining = ar[None, :] >= b[:, None]                                                     # censored: mass in bin >= own bin, plus tail (index K)

    def loss_fn(logits):
        logp = torch.log_softmax(logits, dim=1)                                               # [n, K+1], last = tail
        ll_event = logp.gather(1, b[:, None]).squeeze(1)
        ll_cens = torch.logsumexp(logp.masked_fill(~remaining, -torch.inf), dim=1)
        nll = -(ev * ll_event + (1 - ev) * ll_cens).mean()
        cif = logp[:, :K].exp().cumsum(1)                                                     # [n, K]
        own = cif.gather(1, b[:, None]).squeeze(1)                                            # F_i at its own bin
        at_i = cif[:, b]                                                                      # at_i[j, i] = F_j at i's bin
        gap = own[:, None] - at_i.T                                                           # F_i(t_i) - F_j(t_i)
        rank = torch.exp(-gap[later] / sigma).mean() if later.any() else gap.sum() * 0
        return (1 - alpha) * nll + alpha * rank

    preds = []
    for k in range(n_ens):
        torch.manual_seed(seed * 100 + k)
        net = _mlp(Z.shape[1], hidden, dropout, K + 1)
        _fit(net, loss_fn, Zt, epochs, lr, wd, seed)
        with torch.no_grad():
            cif = torch.log_softmax(net(Zvt), 1)[:, :K].exp().cumsum(1)
            preds.append(cif.sum(1).numpy())
    return np.mean(preds, axis=0)


MODELS_TORCH = {"deep_cox": deep_cox, "deephit_sr": deephit_sr}
