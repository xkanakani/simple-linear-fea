# Simple Linear FEA

標準Pythonだけで動く、必要最小限の2D線形静解析CLI/UIです。カード型入力デッキから節点変位、要素重心応力、支持反力をテキスト出力します。

## 対応範囲

- 解析: 2D平面応力、微小変形、線形静解析
- 自由度: 各節点 `UX`, `UY`
- 要素: `CQUAD4` 4節点四角形、`CTRIA3` 3節点三角形
- 材料/特性: `MAT1`, `PSHELL`
- 境界条件: `SPC`, `SPC1` の成分 `1`, `2`
- 荷重: `FORCE` のグローバル `X/Y` 成分

未対応カードは警告として読み飛ばします。ソリッド、シェル曲げ、回転自由度、座標系変換、非線形、固有値、動解析は対象外です。

## 実行方法

```bash
cd path/to/simple_linear_fea
python3 simple_linear_fea.py examples/cantilever_plate_100_nodes.deck -o result_cantilever.txt
```

サンプル入力を再生成する場合:

```bash
python3 simple_linear_fea.py --write-sample examples/cantilever_plate_100_nodes.deck
```

簡単なUIを起動する場合:

```bash
python3 simple_linear_fea_ui.py
```

macOSでダブルクリック起動する場合:

- Finderで `Simple Linear FEA.app` をダブルクリック
- `Simple Linear FEA.app` はUI本体を同梱しています
- Homebrew PythonでTkinterが使える場合は、古いmacOS付属Pythonよりそちらを優先して起動します
- 起動したら `Load Sample` または `Open Deck...` を押します
- 続けて `Run Analysis` を押すと `Result` 画面に解析結果が表示されます
- うまく起動しない環境では `Open Simple Linear FEA.command` をダブルクリック

macOS付属PythonのTkが古く、画面が白くなる場合は、次を入れてからアプリを再起動してください。

```bash
brew install python-tk@3.14
```

## 入力例

```text
BEGIN
MAT1,1,2.10E11,,0.30
PSHELL,1,1,0.10
GRID,1,,0.0,0.0,0.0
GRID,2,,1.0,0.0,0.0
GRID,3,,1.0,1.0,0.0
GRID,4,,0.0,1.0,0.0
CQUAD4,1,1,1,2,3,4
SPC1,1,12,1,4
FORCE,1,2,0,1000.0,1.0,0.0,0.0
FORCE,1,3,0,1000.0,1.0,0.0,0.0
ENDDATA
```

## 出力内容

- `NODAL DISPLACEMENTS`: 各節点の `UX`, `UY`, 変位ノルム
- `ELEMENT CENTROID STRESSES`: 各要素重心の `SX`, `SY`, `TXY`, von Mises応力
- `SUPPORT REACTIONS`: 拘束自由度の反力

## Disclaimer

Created as a personal project.
The views, opinions, and code expressed in this repository are my own and do not necessarily reflect those of my employer.
This project is not affiliated with, endorsed by, or officially supported by my employer.
