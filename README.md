# 月労管理・打刻システム

GPS付きの出退勤打刻と、月172時間のシミュレーションができる Streamlit アプリです。

```
pip install -r requirements.txt
streamlit run roudou_kanri_app.py
```

## 打刻の保存先を設定する

打刻は Google スプレッドシートに1行ずつ保存されます。設定が済むまで打刻ボタンは押せません。

1. [Google Cloud](https://console.cloud.google.com/) でプロジェクトを作り、[Google Sheets API](https://console.cloud.google.com/apis/library/sheets.googleapis.com) を有効にします。
2. [サービスアカウント](https://console.cloud.google.com/iam-admin/serviceaccounts)を作り、「鍵」タブで JSON 形式の鍵を作ってダウンロードします。
3. 保存用のスプレッドシートを作り、サービスアカウントのメールアドレス（JSON の `client_email`）を「編集者」として共有します。
4. [`.streamlit/secrets.toml.example`](.streamlit/secrets.toml.example) を見本に、スプレッドシートの URL と JSON の内容を登録します。
   - Streamlit Community Cloud の場合：アプリの Settings → Secrets に貼り付けます。
   - 手元で動かす場合：`.streamlit/secrets.toml` に保存します（Git には入りません）。

「打刻記録」シートと見出しは、最初の接続時に自動で作られます。

**鍵の JSON や `secrets.toml` は、リポジトリに絶対に入れないでください。**

アプリにログイン機能はないので、URL を知っている人は誰でも打刻でき、今日の打刻時刻を見られます。位置情報は画面の一覧には出ず、スプレッドシートにだけ保存されます。
