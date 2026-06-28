# fdlike

PySide6 (Qt) で実装した、往年の DOS ファイラー「FD」風の二画面ファイルマネージャです。
Windows の標準的なファイル操作 API を直接使わず、Qt のクロスプラットフォーム機能と
Python の `shutil`/`os` で軽量に動作します。

## セットアップ

```bash
pip install -r requirements.txt
```

## 起動

```bash
python main.py
```

## キー操作（FD風）

| キー | 動作 |
| --- | --- |
| Tab | アクティブなペインを切り替え |
| Ctrl+L | アクティブなペインのパスバーへ移動し、ディレクトリ名を直接入力 |
| Enter | フォルダに入る / ファイルを既定のアプリで開く |
| Backspace | 親ディレクトリへ移動 |
| F2 | リネーム |
| F3 | テキストビュー（読み取り専用） |
| F4 | テキスト編集 |
| F5 | コピー（反対側のペインのディレクトリへ） |
| F6 | 移動（反対側のペインのディレクトリへ） |
| F7 | フォルダ作成 |
| F8 / Delete | 削除（確認あり） |
| Ctrl+R | 両ペインを再読み込み |
| F10 / Ctrl+Q | 終了 |

## 構成

- `main.py` - エントリポイント
- `fdlike/file_pane.py` - `QFileSystemModel` ベースのディレクトリ一覧ペイン
- `fdlike/main_window.py` - 二画面レイアウトとファイル操作・キーバインド
- `fdlike/text_dialog.py` - F3/F4 用の簡易テキストビューア・エディタ
