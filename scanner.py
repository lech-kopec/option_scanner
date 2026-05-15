import pandas as pd
import yfinance as yf
import datetime
import logging
import csv
import os
from typing import List, Dict, Optional

# ========================= CONFIGURATION =========================
EXCEL_FILE_PATH = "/app/sample data.xlsx"
EXCEL_SHEET_NAME = "Sheet2"

# Scanner Settings
MIN_DAYS_TO_EXP = 15
MAX_DAYS_TO_EXP = 45
OTM_PERCENT = 0.15
MIN_BID_PRICE = 0.15
MIN_VOLUME = 5
MIN_OPEN_INTEREST = 50

OUTPUT_CSV = "/app/output/qualified_put_options.csv"
# ================================================================

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class OptionsScanner:
    def __init__(self):
        self.results = []

    def extract_tickers(self):
        """Extract tickers and filter based on upcoming earnings"""
        try:
            df = pd.read_excel(EXCEL_FILE_PATH, sheet_name=EXCEL_SHEET_NAME)
            print("Available columns:", df.columns.tolist())

            # Get tickers
            tickers = df['Symbol'].dropna().astype(str).str.strip().tolist()

            # Get earnings dates and filter tickers
            earnings_dict = {}
            filtered_tickers = []

            if 'Upcoming earnings date' in df.columns:
                today = datetime.date.today()

                for _, row in df.iterrows():
                    ticker = str(row['Symbol']).strip()
                    earnings_val = row.get('Upcoming earnings date')

                    if pd.notna(earnings_val):
                        try:
                            if isinstance(earnings_val, str):
                                earnings_date = datetime.datetime.strptime(earnings_val, "%Y-%m-%d").date()
                            else:
                                earnings_date = earnings_val.date() if hasattr(earnings_val, 'date') else earnings_val

                            earnings_dict[ticker] = earnings_date

                            # === Early Filter: Skip ticker if earnings are too soon ===
                            days_to_earnings = (earnings_date - today).days
                            if days_to_earnings <= 40:          # Adjust this number if needed
                                logging.info(f"⚠️ Skipping entire ticker {ticker} - Earnings in {days_to_earnings} days")
                                continue

                            filtered_tickers.append(ticker)

                        except Exception as e:
                            filtered_tickers.append(ticker)  # Keep if date parsing fails
                    else:
                        filtered_tickers.append(ticker)  # No earnings date = keep it

                logging.info(f"Loaded {len(filtered_tickers)} tickers after earnings filter ({len(tickers)-len(filtered_tickers)} skipped)")
            else:
                logging.warning("Column 'Upcoming earnings date' not found!")
                filtered_tickers = tickers

            return filtered_tickers, earnings_dict

        except Exception as e:
            logging.error(f"Failed to read Excel: {e}")
            return [], {}

    def scan_ticker(self, ticker: str, earnings_dict: dict) -> List[Dict]:
        """No need for earnings check here anymore"""
        logging.info(f"🔍 Scanning {ticker}")
        try:
            stock = yf.Ticker(ticker)
            current_price = stock.info.get('currentPrice') or stock.info.get('regularMarketPrice')
            if not current_price:
                logging.warning(f"No current price found for {ticker}")
                return []

            target_strike = current_price * (1 - OTM_PERCENT)
            today = datetime.date.today()

            for exp_date_str in sorted(stock.options):
                exp_date = datetime.datetime.strptime(exp_date_str, "%Y-%m-%d").date()
                days_to_exp = (exp_date - today).days
                
                if not (MIN_DAYS_TO_EXP <= days_to_exp <= MAX_DAYS_TO_EXP):
                    continue

                chain = stock.option_chain(exp_date_str)
                puts = chain.puts

                qualifying = puts[
                    (puts['strike'] <= target_strike) &
                    (puts['bid'] >= MIN_BID_PRICE) &
                    (puts['volume'] >= MIN_VOLUME) &
                    (puts['openInterest'] >= MIN_OPEN_INTEREST)
                ].sort_values(by='strike')

                if not qualifying.empty:
                    row = qualifying.iloc[0]
                    otm_pct = round((current_price - row['strike']) / current_price * 100, 1)

                    result = {
                        'Ticker': ticker,
                        'Current_Price': round(current_price, 2),
                        'Expiration': exp_date,
                        'Days_to_Exp': days_to_exp,
                        'Strike': round(row['strike'], 2),
                        'OTM_%': otm_pct,
                        'Bid': round(row['bid'], 2),
                        'Implied_Volatility_%': round(row.get('impliedVolatility', 0) * 100, 1),
                        'Volume': int(row.get('volume', 0)),
                        'Open_Interest': int(row.get('openInterest', 0))
                    }

                    self.results.append(result)
                    logging.info(f"✅ Found {ticker} | {exp_date} | Strike ${result['Strike']} | Bid ${result['Bid']}")
                    return [result]

            logging.info(f"No qualifying option found for {ticker}")
            return []

        except Exception as e:
            logging.error(f"Error scanning {ticker}: {e}")
            return []

    def scan_all(self):
        tickers, earnings_dict = self.extract_tickers()
        for ticker in tickers:
            self.scan_ticker(ticker, earnings_dict)
        return self.results

    def export_to_csv(self):
        if not self.results:
            logging.warning("No results to export.")
            return

        fieldnames = ['Ticker', 'Current_Price', 'Expiration', 'Days_to_Exp',
                     'Strike', 'OTM_%', 'Bid', 'Implied_Volatility_%',
                     'Volume', 'Open_Interest']

        os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)

        with open(OUTPUT_CSV, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.results)

        logging.info(f"💾 Exported {len(self.results)} options to {OUTPUT_CSV}")


# ========================= MAIN =========================
def main():
    scanner = OptionsScanner()
    results = scanner.scan_all()

    if results:
        print(f"\n🎯 Found {len(results)} qualifying put options!")
        scanner.export_to_csv()

        df = pd.DataFrame(results)
        print("\n" + "="*130)
        print(df[['Ticker', 'Expiration', 'Days_to_Exp', 'Strike',
                  'OTM_%', 'Bid', 'Implied_Volatility_%']].to_string(index=False))
    else:
        print("No qualifying options found.")


if __name__ == "__main__":
    main()
