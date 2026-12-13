# 日本海軍の戦艦 5級・12隻

同じ行の艦はファイルを共有。伊勢型の2行は同じ2隻の改装前後を示す。

| 艦級 | 艦名 | モデル | ゲーム上の見分け方 |
|---|---|---|---|
| 金剛型 | 金剛・比叡・榛名・霧島 | [高速戦艦](kongo-class-fast.gltf) | 改装後の長い艦体と煙突2本 |
| 扶桑型 | 扶桑・山城 | [戦艦](fuso-class.gltf) | 前にせり出す高い多層艦橋 |
| 伊勢型 | 伊勢・日向 | [戦艦](ise-class.gltf) | 中央から後方に続く階段状の上甲板 |
| 伊勢型 | 伊勢・日向 | [航空戦艦](ise-class-aviation.gltf) | 1943年の改装後。艦尾の幅広い平甲板と白線 |
| 長門型 | 長門・陸奥 | [戦艦](nagato-class.gltf) | 中段の膨らんだ橋楼と幅広の船体 |
| 大和型 | 大和 | [1945年](yamato-1945.gltf) | 明るい甲板、幅広の横桁、上甲板の密な突起 |
| 大和型 | 武蔵 | [1944年](musashi-1944.gltf) | 暗い甲板、張り出した橋楼、上甲板の低い突起 |

信濃は建造中に空母に転用され、空母として完成。第111号艦は建造中止・解体。いずれも完成戦艦の集計とモデルから除外した。

## 利用と制約

右手系、Y上、+Z艦首、原点は水線中央。ゲーム用概寸の幅・全高・長さは [validation.json](validation.json) の game_xyz に記録。各glTF 2.0は埋め込みバッファとマットな単色材質で完結する。船体、甲板、橋楼、煙突、マスト、固定装飾を1メッシュに統合。内部や可動機構は含まない。

独自の低ポリ造形。年は外観のテーマを示す。個別の改装日、橋楼の細部、甲板色や突起の配置は史実どおりと確認できないため、遠景での識別用に脚色した。共有モデルでは姉妹艦間の差異を省略した。

艦名・分類・時期の参照先は [Nihon Kaigun 艦歴一覧](https://www.combinedfleet.com/senkan.htm)、[金剛型](https://en.wikipedia.org/wiki/Kong%C5%8D-class_battlecruiser)、[伊勢型](https://en.wikipedia.org/wiki/Ise-class_battleship)、[大和型](https://en.wikipedia.org/wiki/Yamato-class_battleship)、[米海軍博物館の武蔵](https://www.history.navy.mil/content/history/museums/nmusn/explore/photography/wwii/wwii-japan/ships/musashi-battleship.html)。

## 再生成と検証

このフォルダで以下を順に実行する。

```sh
python3 generate.py
blender -b -t 1 --factory-startup --python-exit-code 1 -P verify.py
```

Blender 4.3.2で7点を個別に読み込み、バッファ範囲・頂点・境界・インデックス・三角形数・面積を検査。検証記録にSHA-256を併記。ゲームエンジン上の表示や衝突判定は未検証。

