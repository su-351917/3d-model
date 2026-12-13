# 冷戦期ゲーム用3Dアセット

ソ連軍・米軍・自衛隊の外観を参考にした、オリジナルの低ポリゴンゲーム用モデル。非機能の外装のみで、運用・製造用データではありません。

- 配置: `assets/<国・組織>/<カテゴリ>/<slug>.gltf`（単体で読み込めるglTF 2.0）
- 座標: 右手系、Y上、前方+Z。地上車両の接地面はY=0。航空機は機体中心を原点、ローター付き機体はローター込み。スケールはゲーム用の概寸。
- 別部品は名前付き。テクスチャなしでも表示できる色付きマテリアル。モデルごとに概寸・部品・制約を同じフォルダに記録。

## 第1弾：27モデル

| 所属 | カテゴリ | モデル |
|---|---|---|
| ソ連軍 | [戦車](assets/ussr/tanks/) | T-55、T-72 |
| ソ連軍 | [輸送車](assets/ussr/transport/) | BMP-1、BTR-80、Ural-375D |
| ソ連軍 | [ヘリ](assets/ussr/helicopters/) | Mi-8、Mi-24 |
| ソ連軍 | [固定翼機](assets/ussr/aircraft/) | MiG-21、MiG-29、An-26 |
| 米軍 | [戦車](assets/usa/tanks/) | M60A3、M1 Abrams |
| 米軍 | [輸送車](assets/usa/transport/) | M113、M35、初期型HMMWV |
| 米軍 | [固定翼機](assets/usa/aircraft/) | F-4 Phantom II、F-16A、C-130H |
| 米軍 | [ヘリ](assets/usa/helicopters/) | UH-1H、UH-60A、AH-1G |
| 自衛隊 | [地上車両](assets/japan/ground/) | 61式戦車、74式戦車、73式大型トラック |
| 自衛隊 | [固定翼機](assets/japan/aircraft/) | F-1、F-4EJ、C-1 |

全27点でBlender 4.3.2によるインポートを確認。各フォルダに生成コードと個別の検証記録があります。Godotやゲーム内の表示・向き・当たり判定・アニメーションはこの時点では確認していません。


## 必須指定モデル

[指定65点の個別ファイル一覧](REQUIRED-MODELS.md)（新規52点・第1弾から13点）。


## 歴史小道具・日米ソ艦艇

[第3弾のカタログ](HISTORICAL-NAVAL-MODELS.md)（134点）。姉妹艦の共用モデルと個艦対応は各艦艇カタログを参照。
