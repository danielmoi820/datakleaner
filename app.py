import io
import json
import re
import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime, timedelta, timezone
import streamlit as st
from pass_store import get_bronze_expiry, init_db, save_pending_checkout
from mpesa_daraja import send_bronze_stk_push
from datetime import datetime, timezone
import streamlit as st
import streamlit.components.v1 as components

from pass_store import get_bronze_expiry, init_db, save_pending_checkout
from mpesa_daraja import send_bronze_stk_push

st.set_page_config(page_title="DataKlena Studio", layout="wide")
     


def is_authenticated() -> bool:
    """Check if the current Streamlit user is logged in."""
    user = getattr(st, "user", None)
    return bool(getattr(user, "is_logged_in", False))


landing_html = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Dataklena Studio</title>
  <style>
    :root {
      --bg: #f8fafc;
      --card: #ffffff;
      --text: #0f172a;
      --muted: #475569;
      --accent: #0f766e;
      --accent-hover: #115e59;
      --border: #e2e8f0;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    body {
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      line-height: 1.6;
      padding: 1.5rem 1rem;
    }

    .container {
      max-width: 920px;
      margin: 0 auto;
    }

    .hero {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 2rem;
      margin-bottom: 1.5rem;
    }

    .badge {
      display: inline-block;
      font-size: 0.8rem;
      font-weight: 600;
      color: var(--accent);
      background: #f0fdfa;
      border: 1px solid #99f6e4;
      padding: 0.25rem 0.7rem;
      border-radius: 999px;
      margin-bottom: 0.75rem;
    }

    h1 {
      font-size: 2rem;
      line-height: 1.2;
      margin-bottom: 0.6rem;
    }

    .subtitle {
      color: var(--muted);
      font-size: 1rem;
      max-width: 68ch;
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 1rem;
    }

    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.25rem;
      display: flex;
      flex-direction: column;
      align-items: flex-start;
    }

    .card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      width: 100%;
      gap: 0.5rem;
      margin-bottom: 0.4rem;
    }

    .card h2 {
      font-size: 1.08rem;
    }

    .status-soon {
      font-size: 0.72rem;
      font-weight: 600;
      color: #b45309;
      background: #fef3c7;
      border: 1px solid #fde68a;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      white-space: nowrap;
    }

    .card p {
      color: var(--muted);
      font-size: 0.93rem;
    }
  </style>
</head>
<body>
  <main class="container">
    <section class="hero">
      <span class="badge">Dataklena Studio</span>
      <h1>Clean Data, Audit Margins &amp; Reconcile Paybills</h1>
      <p class="subtitle">
        Automated spreadsheet cleaning, product margin analysis, and two-file M-PESA Paybill
        reconciliation built for businesses and finance teams.
      </p>
    </section>

    <section class="grid">
      <article class="card">
        <div class="card-header">
          <h2>Data Cleaning</h2>
        </div>
        <p>Normalize headers, strip currency symbols and commas, handle missing values, remove duplicates, and export CSV, Excel, or Parquet.</p>
      </article>

      <article class="card">
        <div class="card-header">
          <h2>Margin Auditing</h2>
          <span class="status-soon">Coming Soon</span>
        </div>
        <p>Track revenue, cost, profit, and margin percentages across items or categories to spot low-margin or loss-making lines.</p>
      </article>

      <article class="card">
        <div class="card-header">
          <h2>Paybill Reconciliation</h2>
          <span class="status-soon">Coming Soon</span>
        </div>
        <p>Match M-PESA Paybill transactions against your master roster to flag matched, partial, or unmatched payments.</p>
      </article>
    </section>
  </main>
</body>
</html>
"""

def is_authenticated() -> bool:
    return bool(getattr(st, "user", None) and getattr(st.user, "is_logged_in", False))


if not is_authenticated():
    components.html(landing_html, height=520, scrolling=True)
    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.button(
            "Continue with Google",
            type="primary",
            on_click=st.login,
            use_container_width=True,
        )
        st.caption("Sign in with your Google account to upload and clean files.")
    st.stop()

# 5. Next comes init_db(), BRONZE_PASS, normalize_kenya_phone(), render_access_gate()
init_db()
...

# ==========================================
# 3. PASTE THE REST RIGHT HERE (after st.stop())
# ==========================================
init_db()

BRONZE_PASS = {
    "name": "Bronze Daily Pass",
    "amount_kes": 50,
    "duration_hours": 24,
}


def normalize_kenya_phone(raw_phone: str) -> str | None:
    digits = "".join(ch for ch in raw_phone if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        return "254" + digits[1:]
    if digits.startswith("254") and len(digits) == 12:
        return digits
    if (digits.startswith("7") or digits.startswith("1")) and len(digits) == 9:
        return "254" + digits
    return None


def render_access_gate() -> str:
    """Returns 'bronze' (all services) or 'starter' (KES 0, remove duplicates only)."""
    email = (getattr(st.user, "email", None) or "guest@example.com").strip().lower()
    expires_at = get_bronze_expiry(email)

    if expires_at:
        remaining = expires_at - datetime.now(timezone.utc)
        hours_left = max(1, int(remaining.total_seconds() // 3600))
        st.caption(f"Bronze Daily Pass active ({hours_left}h remaining) — All services unlocked")
        return "bronze"

    mode = st.session_state.get("access_mode", "starter")

    with st.container(border=True):
        st.subheader("Select Your Plan")
        col_starter, col_bronze = st.columns(2)

        with col_starter:
            st.markdown("### Starter Pack — KES 0")
            st.write("Free tier with **one feature only**: **Remove Duplicates**.")
            if st.button("Continue with Starter (Free)", use_container_width=True):
                st.session_state["access_mode"] = "starter"
                st.rerun()

        with col_bronze:
            st.markdown("### Bronze Daily Pass — KES 50 / day")
            st.write("Unlock **all DataKlena Studio services** for **24 hours** via M-PESA.")
            phone_input = st.text_input("M-PESA Phone Number", placeholder="0712345678")
            phone_254 = normalize_kenya_phone(phone_input)

            if st.button("Pay KES 50 via M-PESA", type="primary", use_container_width=True):
                if not phone_254:
                    st.error("Enter a valid Kenyan mobile number (e.g. 07XX XXX XXX).")
                else:
                    mpesa_cfg = st.secrets["mpesa"]
                    stk_res = send_bronze_stk_push(
                        consumer_key=mpesa_cfg["consumer_key"],
                        consumer_secret=mpesa_cfg["consumer_secret"],
                        shortcode=mpesa_cfg["shortcode"],
                        passkey=mpesa_cfg["passkey"],
                        phone_254=phone_254,
                        callback_url=mpesa_cfg["callback_url"],
                        user_email=email,
                        sandbox=bool(mpesa_cfg.get("sandbox", True)),
                    )
                    checkout_id = stk_res.get("checkout_request_id")
                    if checkout_id:
                        save_pending_checkout(checkout_id, email)
                        st.session_state["last_checkout_id"] = checkout_id
                        st.success("M-PESA prompt sent! Complete the PIN on your phone, then click Check Payment.")
                    else:
                        st.error("Could not start M-PESA prompt. Check your Daraja settings.")

            if st.session_state.get("last_checkout_id") and st.button(
                "Check Payment", key="check_bronze_payment", use_container_width=True
            ):
                st.rerun()

    return mode


# ==========================================
# 4. CALL IT RIGHT BEFORE YOUR MAIN WORKSPACE
# ==========================================
access_mode = render_access_gate()
st.title("Data Cleaner Studio")






if not is_authenticated():
    components.html(landing_html, height=520, scrolling=True)
    st.button("Continue with Google", type="primary", on_click=st.login, use_container_width=True)
    st.stop()

#Your logged-in app code continues here




 #1. Show landing page + Google login button for unauthenticated visitors
if not is_authenticated():
    components.html(landing_html, height=520, scrolling=True)
    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.button(
           "Data Klena Login",
            type="primary",
            on_click=st.login,
            use_container_width=True,
        )
        st.caption("Sign in with your Google account to upload and clean files.")
    st.stop()

components.html(landing_html, height=620, scrolling=True)





def is_authenticated() -> bool:
    return bool(getattr(st, "user", None) and getattr(st.user, "is_logged_in", False))


def is_authenticated() -> bool:
    return bool(getattr(st, "user", None) and getattr(st.user, "is_logged_in", False))


if not is_authenticated():
    components.html(landing_html, height=520, scrolling=True)
    _, center_col, _ = st.columns([1, 2, 1])
    with center_col:
        st.button(
            " Data Klena Login",
            type="primary",
            on_click=st.login,
            use_container_width=True,
        )
        st.caption("Sign in with your Google account to upload and clean files.")
    st.stop()

# Everything below only runs when is_authenticated() is True
#st.title("Data Cleaner Studio")




def to_snake_case(name: str) -> str:
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", name.strip())
    return re.sub(r"_+", "_", cleaned).strip("_").lower()


# 2. Authenticated sidebar: account + global cleaning controls
with st.sidebar:
    st.write(f"**{st.user.name}**")
    st.caption(st.user.email)
    st.button("Sign out", on_click=st.logout, use_container_width=True)
    st.divider()

    st.header("Global Cleaning Options")
    normalize_columns = st.checkbox("Normalize column names (snake_case)", value=True)
    strip_strings = st.checkbox("Trim leading/trailing spaces in text", value=True)
    drop_duplicates = st.checkbox("Remove duplicate rows", value=True)
    clean_numeric_strings = st.checkbox("Strip currency symbols & commas from numbers", value=True)
    parse_dates = st.checkbox("Auto-parse date & timestamp columns", value=True)

    st.divider()
    missing_strategy = st.selectbox(
        "Default missing values strategy",
        options=["none", "drop_rows", "fill_median", "fill_mean", "fill_mode"],
        index=0,
    )
    fill_text_value = st.text_input("Fallback value for missing text", value="Unknown")

    st.divider()
    clip_outliers_iqr = st.checkbox("Clip numeric outliers using IQR", value=False)
    iqr_multiplier = st.slider(
        "IQR multiplier",
        min_value=0.5,
        max_value=5.0,
        value=1.5,
        step=0.1,
        disabled=not clip_outliers_iqr,
    )

st.title("Data Cleaner Studio")
st.caption("Upload a CSV, Excel, or Parquet file, configure column rules, clean, and export.")

uploaded_file = st.file_uploader(
    "Choose a data file",
    type=["csv", "xlsx", "xls", "parquet"],
)

if uploaded_file is None:
    st.info("Upload a CSV, Excel, or Parquet file above to preview and clean your dataset.")
    st.stop()

# Reset cached cleaning output when a new file is uploaded
file_sig = f"{uploaded_file.name}:{uploaded_file.size}"
if st.session_state.get("active_file_sig") != file_sig:
    st.session_state["active_file_sig"] = file_sig
    st.session_state.pop("cleaned_df", None)
    st.session_state.pop("clean_summary", None)
    st.session_state.pop("audit_log", None)

stem = uploaded_file.name.rsplit(".", 1)[0]
suffix = uploaded_file.name.rsplit(".", 1)[-1].lower()
raw_bytes = uploaded_file.getvalue()

if suffix == "csv":
    raw_df = pd.read_csv(io.BytesIO(raw_bytes))
elif suffix in {"xlsx", "xls"}:
    raw_df = pd.read_excel(io.BytesIO(raw_bytes))
else:
    raw_df = pd.read_parquet(io.BytesIO(raw_bytes))

st.success(f"Loaded `{uploaded_file.name}` ({len(raw_df):,} rows × {raw_df.shape[1]} columns).")
st.subheader("Raw Data Preview (First 20 Rows)")
st.dataframe(raw_df.head(20), use_container_width=True)

effective_cols = [
    to_snake_case(str(c)) if normalize_columns else str(c)
    for c in raw_df.columns
]

column_types_payload: dict[str, str] = {}
column_missing_payload: dict[str, dict] = {}

with st.expander("Column-Level Type & Missing Value Overrides", expanded=False):
    st.caption(
        "Customize data types or missing-value handling for specific columns. "
        "Columns left on `auto` / `default` follow the global sidebar settings."
    )
    for raw_col, eff_col in zip(raw_df.columns, effective_cols):
        c1, c2, c3, c4 = st.columns([2.2, 1.5, 1.8, 1.8])
        with c1:
            label = f"**{eff_col}**" if eff_col == str(raw_col) else f"**{eff_col}** *(was `{raw_col}`)*"
            st.markdown(label)
        with c2:
            forced_type = st.selectbox(
                "Type",
                options=["auto", "numeric", "string", "datetime"],
                key=f"type_{eff_col}",
                label_visibility="collapsed",
            )
        with c3:
            col_miss_strat = st.selectbox(
                "Missing strategy",
                options=["default", "none", "drop_rows", "fill_median", "fill_mean", "fill_mode", "fill_custom"],
                key=f"miss_{eff_col}",
                label_visibility="collapsed",
            )
        with c4:
            custom_fill_val = st.text_input(
                "Custom fill value",
                value="",
                placeholder="Custom value...",
                disabled=(col_miss_strat != "fill_custom"),
                key=f"fillval_{eff_col}",
                label_visibility="collapsed",
            )

        if forced_type != "auto":
            column_types_payload[eff_col] = forced_type
        if col_miss_strat != "default":
            column_missing_payload[eff_col] = {
                "strategy": col_miss_strat,
                "value": custom_fill_val,
            }

if st.button("Clean Data", type="primary"):
    with st.spinner("Cleaning dataset..."):
        df = raw_df.copy()
        audit_log: list[dict] = []

        orig_rows, orig_cols = df.shape
        orig_missing = int(df.isna().sum().sum())

        # 1. Normalize column names
        if normalize_columns:
            df.columns = effective_cols
            audit_log.append({"step": "normalize_columns", "details": "Converted headers to snake_case"})

        # 2. Drop completely blank rows
        non_empty = df.dropna(how="all").copy()
        empty_rows_removed = int(orig_rows - len(non_empty))
        df = non_empty
        if empty_rows_removed > 0:
            audit_log.append({"step": "drop_empty_rows", "details": f"Removed {empty_rows_removed} all-blank rows"})

        # 3. Trim whitespace on text columns
        if strip_strings:
            text_cols = df.select_dtypes(include=["object", "string"]).columns
            for col in text_cols:
                mask = df[col].notna()
                df.loc[mask, col] = df.loc[mask, col].astype(str).str.strip()
            if len(text_cols) > 0:
                audit_log.append({"step": "strip_strings", "details": f"Trimmed whitespace in {len(text_cols)} text columns"})

        # 4. Strip currency symbols & commas and apply type overrides
        for col in df.columns:
            forced = column_types_payload.get(col, "auto")
            if forced == "numeric" or (clean_numeric_strings and df[col].dtype == object):
                cleaned_num = (
                    df[col]
                    .astype(str)
                    .str.replace(r"[$€£¥,\s]", "", regex=True)
                    .replace({"": np.nan, "nan": np.nan, "None": np.nan})
                )
                converted = pd.to_numeric(cleaned_num, errors="coerce")
                # Apply if explicitly forced numeric or >=80% of non-null values parsed as numbers
                non_null = df[col].notna().sum()
                if forced == "numeric" or (non_null > 0 and converted.notna().sum() / non_null >= 0.8):
                    df[col] = converted
                    audit_log.append({"step": "numeric_parse", "details": f"Parsed `{col}` as numeric"})
            elif forced == "datetime":
                df[col] = pd.to_datetime(df[col], errors="coerce")
                audit_log.append({"step": "datetime_parse", "details": f"Parsed `{col}` as datetime"})
            elif forced == "string":
                df[col] = df[col].astype("string")
            elif parse_dates and df[col].dtype == object and any(k in col.lower() for k in ("date", "time", "created", "updated")):
                parsed_dt = pd.to_datetime(df[col], errors="coerce")
                non_null = df[col].notna().sum()
                if non_null > 0 and parsed_dt.notna().sum() / non_null >= 0.8:
                    df[col] = parsed_dt
                    audit_log.append({"step": "auto_date_parse", "details": f"Parsed `{col}` as datetime"})

        # 5. Missing values handling (column overrides first, then global strategy)
        rows_before_missing = len(df)
        for col in list(df.columns):
            strat_info = column_missing_payload.get(col)
            strat = strat_info["strategy"] if strat_info else missing_strategy
            if strat == "none" or df[col].isna().sum() == 0:
                continue
            if strat == "drop_rows":
                df = df.dropna(subset=[col])
            elif strat == "fill_custom" and strat_info:
                df[col] = df[col].fillna(strat_info["value"])
            elif strat == "fill_median" and pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].median())
            elif strat == "fill_mean" and pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(df[col].mean())
            elif strat == "fill_mode":
                modes = df[col].mode(dropna=True)
                if not modes.empty:
                    df[col] = df[col].fillna(modes.iloc[0])
                elif not pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(fill_text_value)
            elif strat in {"fill_median", "fill_mean"} and not pd.api.types.is_numeric_dtype(df[col]):
                df[col] = df[col].fillna(fill_text_value)
        missing_rows_dropped = int(rows_before_missing - len(df))

        # 6. Duplicate removal
        dups_removed = 0
        if drop_duplicates:
            before_dups = len(df)
            df = df.drop_duplicates().copy()
            dups_removed = int(before_dups - len(df))
            if dups_removed > 0:
                audit_log.append({"step": "drop_duplicates", "details": f"Removed {dups_removed} duplicate rows"})

        # 7. IQR outlier clipping
        outliers_clipped = 0
        if clip_outliers_iqr:
            num_cols = df.select_dtypes(include=[np.number]).columns
            for col in num_cols:
                q1 = df[col].quantile(0.25)
                q3 = df[col].quantile(0.75)
                iqr = q3 - q1
                if pd.notna(iqr) and iqr > 0:
                    lower = q1 - iqr_multiplier * iqr
                    upper = q3 + iqr_multiplier * iqr
                    clipped_count = int(((df[col] < lower) | (df[col] > upper)).sum())
                    if clipped_count > 0:
                        df[col] = df[col].clip(lower=lower, upper=upper)
                        outliers_clipped += clipped_count
            if outliers_clipped > 0:
                audit_log.append({"step": "clip_outliers_iqr", "details": f"Clipped {outliers_clipped} outlier values"})

        cleaned_missing = int(df.isna().sum().sum())
        summary = {
            "cleaned_rows": int(len(df)),
            "rows_removed": int(empty_rows_removed + missing_rows_dropped + dups_removed),
            "cleaned_columns": int(df.shape[1]),
            "duplicates_removed": dups_removed,
            "cleaned_missing": cleaned_missing,
            "original_missing": orig_missing,
            "outliers_clipped": outliers_clipped,
        }
        st.session_state["cleaned_df"] = df
        st.session_state["clean_summary"] = summary
        st.session_state["audit_log"] = audit_log

# Render results only after "Clean Data" has been clicked for the active file
if "cleaned_df" in st.session_state and "clean_summary" in st.session_state:
    cleaned_df = st.session_state["cleaned_df"]
    summary = st.session_state["clean_summary"]
    audit_log = st.session_state.get("audit_log", [])

    st.subheader("Cleaning Summary")
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Rows", summary["cleaned_rows"], delta=f"{-summary['rows_removed']} removed")
    col2.metric("Columns", summary["cleaned_columns"])
    col3.metric("Duplicates Removed", summary["duplicates_removed"])
    col4.metric(
        "Missing Values",
        summary["cleaned_missing"],
        delta=summary["cleaned_missing"] - summary["original_missing"],
    )
    col5.metric("Outliers Clipped", summary["outliers_clipped"])

    if audit_log:
        st.subheader("Cleaning Audit Log")
        audit_df = pd.DataFrame(audit_log)
        st.dataframe(audit_df, use_container_width=True, hide_index=True)

        audit_json_bytes = json.dumps(audit_log, indent=2).encode("utf-8")
        st.download_button(
            label="Download Audit Log (.json)",
            data=audit_json_bytes,
            file_name=f"audit_log_{stem}.json",
            mime="application/json",
        )

    st.subheader("Cleaned Data Preview")
    st.dataframe(cleaned_df.head(50), use_container_width=True)

    st.subheader("Download Cleaned Dataset")
    csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8")

    xlsx_buf = io.BytesIO()
    with pd.ExcelWriter(xlsx_buf, engine="openpyxl") as writer:
        cleaned_df.to_excel(writer, index=False, sheet_name="Cleaned")
    xlsx_bytes = xlsx_buf.getvalue()

    parquet_buf = io.BytesIO()
    cleaned_df.to_parquet(parquet_buf, index=False)
    parquet_bytes = parquet_buf.getvalue()

    dl_col1, dl_col2, dl_col3 = st.columns(3)
    with dl_col1:
        st.download_button(
            label="Download CSV (.csv)",
            data=csv_bytes,
            file_name=f"cleaned_{stem}.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with dl_col2:
        st.download_button(
            label="Download Excel (.xlsx)",
            data=xlsx_bytes,
            file_name=f"cleaned_{stem}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with dl_col3:
        st.download_button(
            label="Download Parquet (.parquet)",
            data=parquet_bytes,
            file_name=f"cleaned_{stem}.parquet",
            mime="application/octet-stream",
            use_container_width=True,
        )
