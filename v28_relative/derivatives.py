"""Descriptive closing marks only. No use as executable price quotes."""

import zipfile

import numpy as np
import pandas as pd
from v27_execution.engine import require
from v27_execution.replay import sha

from .signals import PAIRS

MANIFEST = "24c9b6f2072914307b4f6ae0a299dea09657dd1637694b463990e940c3db95b5"


def marks(root, cash):
    manifest = root / "verified23/manifest.csv"
    require(sha(manifest) == MANIFEST, "manifest")
    known = {r.url.split("/")[-1]: r.sha256 for r in pd.read_csv(manifest).itertuples()}
    rows = []
    dates = sorted(cash[cash.d.dt.month == 7].d.unique())
    require(len(dates) == 23, "July calendar")
    for d in dates:
        path = root / "raw23" / f"BhavCopy_NSE_FO_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
        require(sha(path) == known[path.name], "FO revision")
        with zipfile.ZipFile(path) as z:
            require(z.namelist() == [path.stem], "member")
        x = pd.read_csv(path, low_memory=False)
        require(
            x.TradDt.eq(str(d.date())).all()
            and x.BizDt.eq(str(d.date())).all()
            and x.Sgmt.eq("FO").all()
            and x.Src.eq("NSE").all()
            and x.FinInstrmId.is_unique,
            "FO identity",
        )
        x = x[
            x.TckrSymb.isin(sum(PAIRS, ())) & x.FinInstrmTp.isin(["STF", "STO"])
        ].copy()
        require(
            x.XpryDt.eq(x.FininstrmActlXpryDt).all()
            and not x.duplicated(["TckrSymb", "XpryDt", "StrkPric", "OptnTp"]).any(),
            "duplicate contract",
        )
        x = x[pd.to_datetime(x.XpryDt) > d]
        for sym, g in x.groupby("TckrSymb"):
            fut = g[g.FinInstrmTp == "STF"].sort_values("XpryDt")
            if fut.empty:
                continue
            f = fut.iloc[0]
            if not (
                f.TtlTradgVol > 0
                and 0 < f.LwPric <= f.ClsPric <= f.HghPric
                and f.NewBrdLotQty > 0
            ):
                continue
            spot = cash.loc[(cash.d == d) & (cash.symbol == sym), "c"].item()
            t = (pd.Timestamp(f.XpryDt) - d).days / 365
            row = {
                "day": str(d.date()),
                "symbol": sym,
                "expiry": f.XpryDt,
                "lot": f.NewBrdLotQty,
                "spot": spot,
                "future": f.ClsPric,
                "basis": f.ClsPric - spot,
                "carry_residual": f.ClsPric - spot * np.exp(0.05 * t),
            }
            opt = g[
                (g.FinInstrmTp == "STO")
                & (g.XpryDt == f.XpryDt)
                & (g.NewBrdLotQty == f.NewBrdLotQty)
                & (g.TtlTradgVol > 0)
                & (g.LwPric > 0)
                & g.ClsPric.between(g.LwPric, g.HghPric)
                & (g.StrkPric > 0)
                & g.OptnTp.isin(["PE", "CE"])
            ]
            pairs = (
                opt.pivot(index="StrkPric", columns="OptnTp", values="ClsPric")
                .reindex(columns=["CE", "PE"])
                .dropna()
            )
            if len(pairs):
                k = min(
                    pairs.index, key=lambda strike: (abs(strike - f.ClsPric), strike)
                )
                c, p = pairs.loc[k]
                row.update(
                    strike=k,
                    call=c,
                    put=p,
                    parity=c - p - np.exp(-0.05 * t) * (f.ClsPric - k),
                )
            rows.append(row)
    return pd.DataFrame(rows)
