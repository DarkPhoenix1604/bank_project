import requests
import pandas as pd
import sqlite3
import warnings
from bs4 import BeautifulSoup
from datetime import datetime

# Suppress warnings for clean output
warnings.filterwarnings("ignore")

pd.set_option('display.max_rows', None)
pd.set_option('display.max_columns', None)

# ------------------------------------------
# Function 1: Log Progress
# ------------------------------------------
def log_progress(message):
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open("code_log.txt", "a") as f:
        f.write(f"{timestamp} : {message}\n")


# ------------------------------------------
# Function 2: Extract
# ------------------------------------------
def extract(url, table_attribs):
    log_progress("Extraction started")

    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.text, 'html.parser')

    tables = soup.find_all('table', {'class': 'wikitable'})
    market_table = tables[2]  # Market cap table

    rows = market_table.find_all('tr')

    data = []
    count = 0

    for row in rows[1:]:
        if count == 10:
            break

        cols = row.find_all('td')
        if len(cols) >= 3:
            name = cols[0].text.strip()
            market_cap = cols[2].text.strip()

            market_cap = market_cap.replace(',', '').split('[')[0].strip()
            market_cap = float(market_cap)

            data.append([name, market_cap])
            count += 1

    df = pd.DataFrame(data, columns=table_attribs)

    log_progress("Extraction completed")
    return df


# ------------------------------------------
# Function 3: Transform
# ------------------------------------------
def transform(df, exchange_rate_path):
    log_progress("Transformation started")

    exchange_rates = pd.read_csv(exchange_rate_path)

    rate_gbp = exchange_rates.loc[exchange_rates['Currency'] == 'GBP', 'Rate'].values[0]
    rate_eur = exchange_rates.loc[exchange_rates['Currency'] == 'EUR', 'Rate'].values[0]
    rate_inr = exchange_rates.loc[exchange_rates['Currency'] == 'INR', 'Rate'].values[0]

    df['MC_GBP_Billion'] = round(df['MC_USD_Billion'] * rate_gbp, 2)
    df['MC_EUR_Billion'] = round(df['MC_USD_Billion'] * rate_eur, 2)
    df['MC_INR_Billion'] = round(df['MC_USD_Billion'] * rate_inr, 2)

    log_progress("Transformation completed")
    return df


# ------------------------------------------
# Function 4: Load to CSV
# ------------------------------------------
def load_to_csv(df, output_path):
    log_progress("Loading to CSV started")
    df.to_csv(output_path, index=False)
    log_progress("Loading to CSV completed")


# ------------------------------------------
# Function 5: Load to Database
# ------------------------------------------
def load_to_db(df, sql_connection, table_name):
    log_progress("Loading to database started")
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)
    log_progress("Loading to database completed")


# ------------------------------------------
# Function 6: Run Query
# ------------------------------------------
def run_query(query_statement, sql_connection):
    log_progress("Query execution started")
    result = pd.read_sql(query_statement, sql_connection)
    print(result)
    log_progress("Query execution completed")


# ------------------------------------------
# Main ETL Process
# ------------------------------------------
if __name__ == "__main__":

    url = "https://en.wikipedia.org/wiki/List_of_largest_banks"
    table_attribs = ['Name', 'MC_USD_Billion']
    exchange_rate_file = "exchange_rate.csv"
    output_csv = "Largest_banks_data.csv"
    db_name = "Banks.db"
    table_name = "Largest_banks"

    log_progress("ETL Job Started")

    df = extract(url, table_attribs)
    df = transform(df, exchange_rate_file)

    print("\nFinal Extracted & Transformed Data:")
    print(df)

    load_to_csv(df, output_csv)

    connection = sqlite3.connect(db_name)
    load_to_db(df, connection, table_name)

    query = f"SELECT * FROM {table_name} LIMIT 5;"
    print("\nQuery Output (Top 5):")
    run_query(query, connection)

    connection.close()

    log_progress("ETL Job Completed")