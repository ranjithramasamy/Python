import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta
import time

# Nifty 50 tickers (NSE symbols with .NS suffix required by Yahoo Finance)
NIFTY_50_TICKERS = sorted(
    {"ADANIENT.NS", "ADANIPORTS.NS", "APOLLOHOSP.NS", "ASIANPAINT.NS", "AXISBANK.NS", "BAJAJ-AUTO.NS", "BAJFINANCE.NS",
     "BAJAJFINSV.NS", "BEL.NS", "BHARTIARTL.NS", "CIPLA.NS", "COALINDIA.NS", "DRREDDY.NS", "EICHERMOT.NS", "GRASIM.NS",
     "HCLTECH.NS", "HDFCBANK.NS", "HDFCLIFE.NS", "HEROMOTOCO.NS", "HINDALCO.NS", "HINDUNILVR.NS", "ICICIBANK.NS",
     "ITC.NS", "INDUSINDBK.NS", "INFY.NS", "JSWSTEEL.NS", "KOTAKBANK.NS", "LT.NS", "M&M.NS", "MARUTI.NS", "NTPC.NS",
     "NESTLEIND.NS", "ONGC.NS", "POWERGRID.NS", "RELIANCE.NS", "SBILIFE.NS", "SHRIRAMFIN.NS", "SBIN.NS", "SUNPHARMA.NS",
     "TCS.NS", "TATACONSUM.NS", "TATAMOTORS.NS", "TATASTEEL.NS", "TECHM.NS", "TITAN.NS", "TRENT.NS", "ULTRACEMCO.NS",
     "WIPRO.NS"})


def fetch_historical_data(ticker, start_date=None, end_date=None, period=None, interval="1d"):
    """
    Fetch historical OHLCV data for a single ticker.
    """
    stock = yf.Ticker(ticker)

    if period:
        df = stock.history(period=period, interval=interval)
    else:
        if not start_date:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
        if not end_date:
            end_date = datetime.now().strftime("%Y-%m-%d")
        df = stock.history(start=start_date, end=end_date, interval=interval)

    if df.empty:
        return None

    df.reset_index(inplace=True)
    df["Ticker"] = ticker
    return df


def fetch_all_and_combine(tickers, start_date=None, end_date=None, period="1y",
                           interval="1d", output_file="nifty50_combined.csv", pause=0.5):
    """
    Fetch historical data for all given tickers and write a single combined CSV.

    Parameters:
        tickers (list): List of NSE ticker symbols (with .NS suffix)
        start_date / end_date (str): 'YYYY-MM-DD' (used only if period is None)
        period (str): e.g. '1mo', '6mo', '1y', '5y', 'max' (overrides start/end if set)
        interval (str): '1d', '1wk', '1mo', '1h' etc.
        output_file (str): path of the combined CSV to write
        pause (float): delay (seconds) between requests to avoid rate-limiting

    Returns:
        pandas.DataFrame combining all tickers' data
    """
    all_frames = []
    failed = []

    for i, ticker in enumerate(tickers, 1):
        print(f"[{i}/{len(tickers)}] Fetching {ticker}...")
        try:
            df = fetch_historical_data(ticker, start_date, end_date, period, interval)
            if df is None:
                print(f"  -> No data found for {ticker}")
                failed.append(ticker)
                continue
            all_frames.append(df)
        except Exception as e:
            print(f"  -> Error fetching {ticker}: {e}")
            failed.append(ticker)

        time.sleep(pause)  # be polite to the API / avoid throttling

    if not all_frames:
        raise RuntimeError("No data fetched for any ticker.")

    combined_df = pd.concat(all_frames, ignore_index=True)

    # --- Format the Date column as mm/dd/yyyy hh:mm:ss ---
    date_col = "Date" if "Date" in combined_df.columns else "Datetime"
    combined_df[date_col] = pd.to_datetime(combined_df[date_col])
    # Strip timezone info if present (Yahoo returns tz-aware timestamps)
    if combined_df[date_col].dt.tz is not None:
        combined_df[date_col] = combined_df[date_col].dt.tz_localize(None)
    combined_df[date_col] = combined_df[date_col].dt.strftime("%m/%d/%Y %H:%M:%S")
    combined_df.rename(columns={date_col: "Date"}, inplace=True)

    # --- Strip .NS suffix from Ticker column for output ---
    combined_df["Ticker"] = combined_df["Ticker"].str.replace(".NS", "", regex=False)

    # Reorder columns so Ticker, Date come first
    cols = ["Ticker", "Date"] + [c for c in combined_df.columns if c not in ("Ticker", "Date")]
    combined_df = combined_df[cols]

    combined_df.to_csv(output_file, index=False, sep=",")

    print(f"\nDone. Success: {len(all_frames)}/{len(tickers)}")
    if failed:
        print("Failed tickers:", failed)
    print(f"Combined CSV saved to: {output_file}")

    return combined_df


if __name__ == "__main__":
    combined = fetch_all_and_combine(
        tickers=NIFTY_50_TICKERS,
        period="1y",
        interval="1d",
        output_file="nifty50_combined.csv"
    )

    print("\nSample combined data:")
    print(combined.head())
    print(f"\nTotal rows across all tickers: {len(combined)}")