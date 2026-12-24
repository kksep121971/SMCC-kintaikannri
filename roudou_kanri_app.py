import calendar
from datetime import datetime, timedelta
import logging
import pandas as pd
import pytz
import streamlit as st
from streamlit_geolocation import streamlit_geolocation

import punch_store

logger = logging.getLogger(__name__)

# 🚀 画面設定
st.set_page_config(
    layout="wide", page_title="月労管理・打刻システム", page_icon="⏱"
)

# 🎨 visual polishing & fonts
st.markdown(
    """
    <style>
    html, body, [class*="css"], .stText, .stMarkdown, p, h1, h2, h3, h4, h5, h6, select, input, button, table {
        font-family: "Meiryo", "Hiragino Kaku Gothic ProN", "MS PGothic", sans-serif !important;
    }
    .main-title {
        text-align: center; 
        color: #2C3E50; 
        border-bottom: 2px solid #3498DB; 
        padding-bottom: 5px; 
        margin-bottom: 10px;
        font-weight: bold;
        font-size: 1.4rem !important;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 20px;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        font-weight: bold;
        font-size: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<h1 class="main-title">⏱ 月労管理・打刻システム <span style="font-size:'
    ' 0.5em; color: #7F8C8D;">Ver 1.10</span></h1>',
    unsafe_allow_html=True,
)

# 🕒 時刻・タブ設定
jst = pytz.timezone('Asia/Tokyo')
now = datetime.now(jst)

tab1, tab2 = st.tabs(['📍 今日の打刻 (GPS)', '📊 月労シミュレーション (172h)'])

# ==========================================
# TAB 1: GPS打刻機能
# ==========================================
DUPLICATE_SECONDS = 60


def record_punch(kind, lat, lon, map_url):
  """打刻を保存し、保存できたときだけ True を返す。"""
  punched_at = datetime.now(jst)
  # 連打で処理が中断されても保存済みと分かるよう、保存の直後に
  # Streamlit の機能を挟まず、この辞書へ直接書き込む。
  last_saved = st.session_state.setdefault('last_saved', {})
  last_at = last_saved.get(kind)
  if last_at and (punched_at - last_at).total_seconds() < DUPLICATE_SECONDS:
    st.info(f"【{kind}】は {last_at.strftime('%H:%M:%S')} に保存済みです。")
    return False

  try:
    punch_store.save_punch(kind, punched_at, lat, lon, map_url)
    last_saved[kind] = punched_at
  except Exception:
    logger.exception('打刻の保存に失敗')
    st.error(
        '🚫 打刻の保存を確認できませんでした。'
        'スプレッドシートを確認してから、もう一度打刻してください。'
    )
    return False
  finally:
    punch_store.load_punches.clear()

  st.success(f"✅ 【{kind}】{punched_at.strftime('%m/%d %H:%M:%S')} を保存しました")
  return True


with tab1:
  storage_ready = punch_store.is_configured()
  st.subheader('📍 現場出退勤記録')
  st.info(
      '「Get Location」を押して位置情報を許可した後、打刻してください。'
  )

  # 位置情報コンポーネント
  location = streamlit_geolocation()

  if location.get('latitude'):
    lat = location['latitude']
    lon = location['longitude']
    map_url = f'https://www.google.com/maps?q={lat},{lon}'

    st.success('✅ 現在地を確認しました')
    st.markdown(f'🔗 [地図で場所を確認する]({map_url})')

    if not storage_ready:
      st.error(
          '🚫 保存先のスプレッドシートが未設定のため、打刻できません。'
          'README の「打刻の保存先を設定する」を見て設定してください。'
      )

    col1, col2 = st.columns(2)
    with col1:
      if st.button(
          '🏁 出勤打刻',
          use_container_width=True,
          type='primary',
          disabled=not storage_ready,
      ):
        if record_punch('出勤', lat, lon, map_url):
          st.balloons()
    with col2:
      if st.button(
          '🏃 退勤打刻', use_container_width=True, disabled=not storage_ready
      ):
        if record_punch('退勤', lat, lon, map_url):
          st.snow()
  else:
    st.warning('📡 位置情報を取得してください。')

  if storage_ready:
    st.write('---')
    st.caption('🗒 今日の打刻（スプレッドシートに保存済み）')
    try:
      today_punches = punch_store.load_punches(now.strftime('%Y-%m-%d'))
    except Exception:
      logger.exception('打刻の読み込みに失敗')
      st.warning('⚠️ 保存済みの打刻を読み込めませんでした。')
    else:
      if today_punches:
        st.table(pd.DataFrame(today_punches))
      else:
        st.caption('まだ打刻がありません。')

# ==========================================
# TAB 2: 172hシミュレーション機能
# ==========================================
with tab2:

  # 🚀 操作マニュアル（ダイアログ）
  @st.dialog('📖 操作マニュアル')
  def show_manual():
    st.markdown("""
        ### ⏱ 月労時間数見込み計算 操作マニュアル
        このツールは、毎月の「総勤務時間」と「基本時間（172h判定用）」をシミュレーションするためのものです。
        
        1. **初期設定**: 画面上の「年・月・付休・公休」を選びます。
        2. **シフト入力**: 表の区分や時間をタップして編集します。
        3. **休みの区分は時刻が自動クリア**: 区分を「公休」「付休」「振休」にすると、出勤・退出・休憩の時刻が自動で消えます。
        4. **変更マーク（✏️）**: デフォルト（区分・時刻）から変更した行には✏️マークが付きます。どこをカスタマイズしたか一目で分かります。
        5. **土日祝の色分け**: 曜日の欄に🔵（土曜）・🔴（日曜・祝日）のマークが付きます。
        6. **振休反映（自動 / 手動）**: 「自動」は休出を古い順に振休の日数分だけ自動ペアリング。「手動」は反映する休出日を自分でチェックして選べます。
        7. **連勤チェック**: 7日以上の連勤で🚨警告、5〜6日でも⚠️注意が出ます。
        8. **残業チェック**: 1日8時間を超えた分は残業時間として自動集計されます。
        9. **未入力日**: 出勤区分なのに時刻が未入力の日は、172h達成に必要な平均時間の目安計算に使われます。
        10. **グラフ・サマリー**: 日別勤務時間の棒グラフと、区分別（公休・付休・出勤など）の日数・時間集計表を確認できます。
        """)

  # 設定エリア
  with st.container():
    c1, c2, c3, c4 = st.columns([1, 1, 2, 2])
    selected_year = c1.number_input('年', 2024, 2030, 2026)
    selected_month = c2.number_input('月', 1, 12, now.month)
    weekdays_jp = ['月', '火', '水', '木', '金', '土', '日']
    default_added_off_days = c3.multiselect(
        '付休', weekdays_jp, default=['土']
    )
    default_off_days = c4.multiselect('公休', weekdays_jp, default=['日'])

    b1, b2, b3 = st.columns([1.5, 1, 1])
    hide_notes = b1.toggle('備考を隠す（スマホ用）', value=False)
    if b2.button('📖 ヘルプ表示', use_container_width=True):
      show_manual()
    if b3.button('🔄 リセット', use_container_width=True):
      st.session_state.df_month = None
      st.rerun()

  # 祝日リスト（2026年対応）
  holidays = [
      '2026-01-01',
      '2026-01-12',
      '2026-02-11',
      '2026-02-23',
      '2026-03-20',
      '2026-04-29',
      '2026-05-03',
      '2026-05-04',
      '2026-05-05',
      '2026-05-06',
      '2026-07-20',
      '2026-08-11',
      '2026-09-21',
      '2026-09-22',
      '2026-09-23',
      '2026-10-12',
      '2026-11-03',
      '2026-11-23',
  ]

  if 'df_month' not in st.session_state or st.session_state.df_month is None:
    num_days = calendar.monthrange(selected_year, selected_month)[1]
    data = []
    for day in range(1, num_days + 1):
      date_obj = datetime(selected_year, selected_month, day)
      wd = weekdays_jp[date_obj.weekday()]
      is_h = date_obj.strftime('%Y-%m-%d') in holidays
      if is_h or wd == '日':
        color_mark = '🔴'
      elif wd == '土':
        color_mark = '🔵'
      else:
        color_mark = ''
      disp_wd = color_mark + wd + ('(祝)' if is_h else '')
      kubun = (
          '出勤'
          if not (wd in default_off_days or wd in default_added_off_days)
          else ('公休' if wd in default_off_days else '付休')
      )
      if is_h:
        kubun = '出勤'
      s, e, b = (
          ('9:00', '17:00', '1:00') if kubun == '出勤' else ('', '', '0:00')
      )
      data.append({
          '日付': day,
          '曜日': disp_wd,
          '変更': '',
          '区分': kubun,
          '出勤': s,
          '退出': e,
          '休憩': b,
          '備考': '',
          '_default_kubun': kubun,
          '_default_s': s,
          '_default_e': e,
          '_default_b': b,
      })
    st.session_state.df_month = pd.DataFrame(data)

  # カレンダー表示設定
  col_config = {
      '日付': st.column_config.NumberColumn('日', width='small'),
      '曜日': st.column_config.TextColumn('曜', width='small'),
      '変更': st.column_config.TextColumn('✏️', width='small', help='デフォルトから変更された行'),
      '区分': st.column_config.SelectboxColumn(
          '区分',
          options=['公休', '付休', '休出', '振休', '出勤'],
          width='small',
      ),
      '出勤': st.column_config.TextColumn('出勤', width='small'),
      '退出': st.column_config.TextColumn('退出', width='small'),
      '休憩': st.column_config.SelectboxColumn(
          '休憩',
          options=['0:00', '0:45', '1:00', '1:15', '1:30', '2:00'],
          width='small',
      ),
      '備考': (
          None
          if hide_notes
          else st.column_config.TextColumn('備考', width='large')
      ),
      '_default_kubun': None,
      '_default_s': None,
      '_default_e': None,
      '_default_b': None,
  }

  # データ編集（前半・後半に分割表示）
  df = st.session_state.df_month
  cl, cr = st.columns(2)
  # 行数ぶん高さを確保してスクロールなしで全部表示する
  left_df = df.iloc[:15]
  right_df = df.iloc[15:]
  row_h, header_h, padding = 35, 38, 3
  left_height = header_h + row_h * len(left_df) + padding
  right_height = header_h + row_h * len(right_df) + padding

  with cl:
    ed1 = st.data_editor(
        left_df,
        column_config=col_config,
        disabled=['日付', '曜日', '変更'],
        hide_index=True,
        use_container_width=True,
        height=left_height,
        key='ed1',
    )
  with cr:
    ed2 = st.data_editor(
        right_df,
        column_config=col_config,
        disabled=['日付', '曜日', '変更'],
        hide_index=True,
        use_container_width=True,
        height=right_height,
        key='ed2',
    )

  edited_df = pd.concat([ed1, ed2])

  # 区分が「公休」「付休」「振休」になったら時刻をクリア
  off_kubun = ['公休', '付休', '振休']
  off_mask = edited_df['区分'].isin(off_kubun)
  edited_df.loc[off_mask, '出勤'] = ''
  edited_df.loc[off_mask, '退出'] = ''
  edited_df.loc[off_mask, '休憩'] = '0:00'

  # デフォルトから変更されている行に✏️マークをつける
  changed_mask = (
      (edited_df['区分'] != edited_df['_default_kubun'])
      | (edited_df['出勤'] != edited_df['_default_s'])
      | (edited_df['退出'] != edited_df['_default_e'])
      | (edited_df['休憩'] != edited_df['_default_b'])
  )
  edited_df['変更'] = changed_mask.map({True: '✏️', False: ''})

  if not edited_df.equals(st.session_state.df_month):
    st.session_state.df_month = edited_df.copy()
    st.rerun()

  # ------------------------------------------------
  # 計算ロジック
  # ------------------------------------------------
  total_h, base_h, overtime_h = 0.0, 0.0, 0.0
  k_list, f_list = [], []
  daily_hours = []  # グラフ・連勤判定用
  error_days = []   # 時刻フォーマット不正の日
  unfilled_workdays = 0  # 出勤区分なのに時刻未入力の日数

  for _, r in edited_df.iterrows():
    dur = 0.0
    has_time = ':' in str(r['出勤']) and ':' in str(r['退出'])

    if has_time:
      try:
        sh, sm = map(int, str(r['出勤']).split(':'))
        eh, em = map(int, str(r['退出']).split(':'))
        bh, bm = map(int, str(r['休憩']).split(':'))
        dur = (eh + em / 60) - (sh + sm / 60) - (bh + bm / 60)
        if dur < 0:
          dur += 24
        total_h += dur
        if r['区分'] == '出勤':
          base_h += dur
          if dur > 8:
            overtime_h += dur - 8
        if r['区分'] == '休出':
          k_list.append({'日付': int(r['日付']), '時間': round(dur, 2)})
      except (ValueError, ZeroDivisionError):
        error_days.append(int(r['日付']))
    else:
      if r['区分'] == '出勤':
        unfilled_workdays += 1

    if r['区分'] == '振休':
      f_list.append(r['日付'])

    daily_hours.append({
        '日付': int(r['日付']),
        '区分': r['区分'],
        '時間': round(dur, 2),
        '勤務日': r['区分'] in ('出勤', '休出'),
    })

  # 振休反映（自動 / 手動）
  st.caption('🔄 振休の反映方法')
  reflect_mode = st.radio(
      '反映モード', ['自動', '手動'], horizontal=True, label_visibility='collapsed'
  )

  if reflect_mode == '自動':
    comp = min(len(k_list), len(f_list))
    reflected_h = sum(d['時間'] for d in k_list[:comp])
    selected_dates = [d['日付'] for d in k_list[:comp]]
  else:
    if not k_list:
      st.caption('（休出がまだ入力されていません）')
      comp, reflected_h, selected_dates = 0, 0.0, []
    else:
      options = [f"{d['日付']}日（{d['時間']:.2f}h）" for d in k_list]
      default_n = min(len(options), len(f_list))
      selected = st.multiselect(
          '振休として反映する休出日を選んでね', options, default=options[:default_n]
      )
      selected_idx = [options.index(s) for s in selected]
      selected_dates = [k_list[i]['日付'] for i in selected_idx]
      reflected_h = sum(k_list[i]['時間'] for i in selected_idx)
      comp = len(selected_idx)
      if comp > len(f_list):
        st.warning(
            f'⚠️ 選択した休出日（{comp}件）が振休の日数（{len(f_list)}件）より多いよ。'
        )

  final_base = base_h + reflected_h

  # 最大連続勤務日数の判定
  max_streak, cur_streak, streak_start = 0, 0, None
  worst_streak_range = None
  for row in daily_hours:
    if row['勤務日']:
      cur_streak += 1
      if streak_start is None:
        streak_start = row['日付']
      if cur_streak > max_streak:
        max_streak = cur_streak
        worst_streak_range = (streak_start, row['日付'])
    else:
      cur_streak = 0
      streak_start = None

  # 区分別サマリー
  summary_df = (
      pd.DataFrame(daily_hours)
      .groupby('区分')
      .agg(日数=('日付', 'count'), 合計時間=('時間', 'sum'))
      .reset_index()
  )
  summary_df['合計時間'] = summary_df['合計時間'].round(2)

  # 172h達成に必要な平均時間の目安
  shortage = 172 - final_base
  needed_avg = (
      shortage / unfilled_workdays if unfilled_workdays > 0 and shortage > 0 else None
  )

  st.markdown('---')

  # ------------------------------------------------
  # 警告・アラート表示
  # ------------------------------------------------
  if error_days:
    st.error(f'🚫 時刻の入力形式が不正な日があります（{error_days}日）。"9:00"のような形式で入力してください。')

  if max_streak >= 7:
    s, e = worst_streak_range
    st.error(f'🚨 連勤警告：{s}日〜{e}日の間に {max_streak}日連続勤務があります。')
  elif max_streak >= 5:
    st.warning(f'⚠️ 連勤注意：最大 {max_streak}日連続勤務です（{worst_streak_range[0]}〜{worst_streak_range[1]}日）。')

  if comp > 0:
    st.info(f'🔄 振休反映：{comp}件ペアリング済（+{reflected_h:.2f} h）')

  if final_base < 172:
    if needed_avg:
      st.warning(
          f'⚠️ 基本時間不足：あと {shortage:.2f} h。'
          f' 未入力の出勤日 {unfilled_workdays}日 に均等配分すると'
          f' 1日あたり平均 {needed_avg:.2f} h が必要です。'
      )
    else:
      st.warning(f'⚠️ 基本時間不足：あと {shortage:.2f} h（未入力の出勤日なし）')
  else:
    st.success(f'✅ 基本時間172hを達成見込みです（+{final_base - 172:.2f} h）')

  # ------------------------------------------------
  # メトリクス表示
  # ------------------------------------------------
  r1, r2, r3, r4 = st.columns(4)
  r1.metric('🔥 総勤務時間', f'{total_h:.2f} h')
  r2.metric('🏢 振休反映後', f'{base_h + reflected_h:.2f} h')
  r3.metric('✨ 基本時間', f'{final_base:.2f} h', delta=f'{final_base - 172:.2f} h vs 172h')
  r4.metric('⏰ 残業時間（8h超過分）', f'{overtime_h:.2f} h')

  # 172h達成度バー
  progress_ratio = min(final_base / 172, 1.0) if 172 > 0 else 0
  st.progress(progress_ratio, text=f'172h達成度: {progress_ratio * 100:.1f}%')

  # ------------------------------------------------
  # グラフ・詳細表示
  # ------------------------------------------------
  gcol1, gcol2 = st.columns([2, 1])
  with gcol1:
    st.caption('📈 日別勤務時間の推移')
    chart_df = pd.DataFrame(daily_hours).set_index('日付')[['時間']]
    st.bar_chart(chart_df, height=250)
  with gcol2:
    st.caption('📋 区分別サマリー')
    st.dataframe(summary_df, hide_index=True, use_container_width=True)
