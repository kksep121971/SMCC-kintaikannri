"""打刻データを Google スプレッドシートに保存・読み込みするモジュール。"""

import gspread
import streamlit as st

HEADER = ['日付', '時刻', '区分', '緯度', '経度', '地図URL']
DEFAULT_WORKSHEET = '打刻記録'
TIMEOUT_SECONDS = 15


def is_configured():
  """接続情報（secrets）が登録されているかを返す。"""
  try:
    return bool(
        st.secrets['punch_sheet']['spreadsheet_url']
        and st.secrets['gcp_service_account']
    )
  except (KeyError, FileNotFoundError):
    return False


@st.cache_resource(ttl=3600, show_spinner=False)
def _get_worksheet():
  client = gspread.service_account_from_dict(
      dict(st.secrets['gcp_service_account']),
      scopes=['https://www.googleapis.com/auth/spreadsheets'],
  )
  client.set_timeout(TIMEOUT_SECONDS)
  config = st.secrets['punch_sheet']
  book = client.open_by_url(config['spreadsheet_url'])
  title = config.get('worksheet', DEFAULT_WORKSHEET)
  try:
    sheet = book.worksheet(title)
  except gspread.WorksheetNotFound:
    sheet = book.add_worksheet(title=title, rows=1000, cols=len(HEADER))
  if not sheet.row_values(1):
    sheet.append_row(HEADER, table_range='A1')
  return sheet


def save_punch(kind, punched_at, lat, lon, map_url):
  """打刻を1行追加する。失敗したときは例外を投げる。"""
  _get_worksheet().append_row(
      [
          punched_at.strftime('%Y-%m-%d'),
          punched_at.strftime('%H:%M:%S'),
          kind,
          lat,
          lon,
          map_url,
      ],
      insert_data_option='INSERT_ROWS',
      table_range='A1',
  )


@st.cache_data(ttl=60, show_spinner=False)
def load_punches(date_str):
  """指定日（YYYY-MM-DD）の打刻を [{'時刻', '区分'}] で返す。

  アプリのURLを知っている人には見えるため、位置情報は返さない。
  """
  rows = _get_worksheet().get('A2:C')
  return [
      {'時刻': row[1], '区分': row[2]}
      for row in rows
      if len(row) >= 3 and row[0] == date_str
  ]
