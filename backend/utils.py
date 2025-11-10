import re
import pandas as pd
from typing import Tuple

def parse_header_from_filename(filename: str) -> Tuple[str, str]:
    """
    从文件名严格解析:
      - Client 名：前缀 'Client'，取后缀（如 'ClientDEF' -> 'DEF'）
      - RunID：严格匹配 ^R\d+$ （如 'R001002'）
    """
    base = filename.split("/")[-1].split("\\")[-1]
    name = base.replace(".csv", "")
    parts = name.split("_")

    client = None
    run_id = None
    for p in parts:
        if p.startswith("Client") and len(p) > len("Client"):
            client = p[len("Client"):]
        if re.fullmatch(r"R\d+", p):
            run_id = p
    return client, run_id

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df

def melt_timeseries(df: pd.DataFrame, pump1_name: str, pump2_name: str) -> pd.DataFrame:
    """
    兼容两种格式：
      A) “长表”：
         列为  Time Stamp | Parameter | Process value | Units
         （常见现象：读入后出现很多 Unnamed 列，真正表头在第 2 行）
      B) “宽表”：
         列为  'Time Stamp' 和若干 '<Param> Process value' / '<Param> Units'
         （如 Pump1、Pump2、pH、Temperature 各占一列）
    返回统一的整洁表：columns = [time(datetime), parameter(str), value(float), units(str|None)]
    """
    df = df.copy()

    # --- 修复“第二行才是表头”的情况（很多 Unnamed 列） ---
    if all(str(c).startswith("Unnamed") for c in df.columns):
        header_row = df.iloc[0].tolist()
        cols = df.columns.tolist()
        mapping = {cols[i]: str(header_row[i]) for i in range(len(cols))}
        df = df.rename(columns=mapping).iloc[1:].reset_index(drop=True)

    # 清理名为 'nan' 或空白的列名
    df.columns = [str(c).strip() for c in df.columns]
    drop_cols = [c for c in df.columns if c.lower() == "nan" or c.strip() == ""]
    if drop_cols:
        df = df.drop(columns=drop_cols)

    cols_lower = {c.lower(): c for c in df.columns}

    # ------------ 路径 A：长表 ------------
    if {"time stamp", "parameter", "process value"}.issubset(cols_lower.keys()):
        ts_col = cols_lower["time stamp"]
        param_col = cols_lower["parameter"]
        pv_col = cols_lower["process value"]
        u_col = cols_lower.get("units")

        # 将参数 Pump1/Pump2 重命名为选择的标签
        def _map_param(p):
            if isinstance(p, str):
                pl = p.strip().lower()
                if pl == "pump1": return pump1_name
                if pl == "pump2": return pump2_name
            return p

        out = df[[ts_col, param_col, pv_col] + ([u_col] if u_col else [])].copy()
        out[param_col] = out[param_col].map(_map_param)

        # Time Stamp 是“经过分钟数”：给固定起点，转为 datetime
        base = pd.Timestamp("2000-01-01 00:00:00")
        ts_vals = pd.to_numeric(out[ts_col], errors="coerce")
        out["time"] = base + pd.to_timedelta(ts_vals, unit="m")

        out = out.rename(columns={
            param_col: "parameter",
            pv_col: "value",
            u_col if u_col else "Units": "units"
        })

        out = out[["time", "parameter", "value", "units"]]
        out = out.dropna(subset=["value"])
        out["value"] = pd.to_numeric(out["value"], errors="coerce")
        out = out.dropna(subset=["value"]).sort_values("time")
        return out

    # ------------ 路径 B：宽表（兜底） ------------
    time_col = None
    for c in df.columns:
        cl = c.strip().lower()
        if cl in ["time", "timestamp", "time stamp"] or ("time" in cl and "stamp" in cl):
            time_col = c
            break
    if time_col is None:
        raise ValueError("Could not find a 'Time Stamp' column.")

    # 将 Pump1/Pump2 的显示名替换为用户选择的标签
    rename_map = {}
    for c in df.columns:
        cl = c.strip().lower()
        if cl.startswith("pump1"):
            rename_map[c] = c.replace("Pump1", pump1_name)
        elif cl.startswith("pump2"):
            rename_map[c] = c.replace("Pump2", pump2_name)
    df = df.rename(columns=rename_map)

    records = []
    for c in df.columns:
        if c.endswith("Process value"):
            p = c.replace(" Process value", "")
            pv_col = c
            u_col = f"{p} Units" if f"{p} Units" in df.columns else None
            for _, row in df.iterrows():
                ts = pd.to_datetime(row[time_col], errors="coerce")
                val = row.get(pv_col, None)
                if pd.isna(val):
                    continue
                units = row.get(u_col, None) if u_col else None
                records.append({
                    "time": ts,
                    "parameter": p,
                    "value": float(val),
                    "units": None if pd.isna(units) else str(units)
                })

    tidy = pd.DataFrame.from_records(records).sort_values("time")
    if tidy.empty:
        raise ValueError("No '<Param> Process value' columns found in wide format.")
    return tidy

