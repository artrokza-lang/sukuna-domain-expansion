# Sukuna Fight — AR Gesture & Voice Game

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green?logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10.21-orange)
![NumPy](https://img.shields.io/badge/NumPy-Neural%20Network-blue?logo=numpy)
![Vosk](https://img.shields.io/badge/Vosk-Offline%20Speech-yellow)
![Pygame](https://img.shields.io/badge/Pygame-Audio-red)
![Pillow](https://img.shields.io/badge/Pillow-Graphics-purple)
![VS Code](https://img.shields.io/badge/VS%20Code-IDE-blue)
![Git](https://img.shields.io/badge/Git-Version%20Control-orange?logo=git)
![OpenAI](https://img.shields.io/badge/AI-Assisted%20Development-black)
![Tests](https://img.shields.io/badge/Tests-118%20Passed-brightgreen)
![Project](https://img.shields.io/badge/Project-Non--Commercial-lightgrey)

![Game environment](scenery/clean.png)

**Languages:** English | 日本語 | Русский

---

# 🇬🇧 English

## About the project

Sukuna Fight is an experimental augmented reality fighting game inspired by the anime and manga Jujutsu Kaisen.

Instead of a traditional controller, the player interacts with the game using body movements, hand gestures and voice commands captured through a webcam and microphone.

The main opponent is Mahoraga, an adaptive virtual enemy capable of learning the player's attack patterns.

The project explores computer vision, artificial intelligence, real-time graphics, human-computer interaction and game mechanics.

## Disclaimer

This is an unofficial, free, non-commercial educational and experimental fan project.

It is not affiliated with, endorsed by or sponsored by the original creators, publishers or rights holders of Jujutsu Kaisen.

I do not claim ownership of the original characters, fictional universe, names or third-party materials used or referenced in this project.

No commercial use of this project is intended.

If a legitimate rights holder raises a concern, I am prepared to remove the relevant materials or delete the entire repository if necessary.

Contact: [artrokza@gmail.com](mailto:artrokza@gmail.com)

## Development and AI assistance

The project was developed with the assistance of artificial intelligence tools, including ChatGPT.

AI assistance was used for:

- Software development and debugging.
- Exploring implementation approaches.
- Code refactoring and optimization.
- Creating and modifying graphical assets.
- Preparing documentation and automated tests.

The project's concept, gameplay requirements, experiments and iterative improvements were directed by the developer.

The purpose of this repository is to demonstrate practical experience with modern development tools, computer vision, game architecture and AI-assisted engineering.

## Technology stack

| Technology | Purpose |
|---|---|
| Python 3.12 | Main programming language |
| OpenCV | Real-time video processing |
| MediaPipe | Face, hand and body tracking |
| NumPy | Numerical computing and neural network implementation |
| Vosk | Offline speech recognition |
| PyAudio | Microphone input |
| RapidFuzz | Approximate voice command matching |
| Pillow | Graphics, sprites and interface rendering |
| Pygame | Game audio and sound effects |
| unittest | Automated testing |
| Black | Source code formatting |
| Visual Studio Code | Development environment |
| Git / GitHub | Version control and project management |
| ChatGPT | AI-assisted development |

## Key features

- Real-time AR facial markings.
- Hand and body gesture recognition.
- Offline multilingual voice recognition.
- Seated and full-body gameplay modes.
- Three difficulty levels.
- Adaptive opponent using a small neural network.
- Dynamic virtual backgrounds and environmental destruction.
- Visual hit effects attached to tracked body coordinates.
- Animated fire effects and magical arrows.
- Mask calibration.
- Multilingual interface supporting English, Japanese and Russian.
- Sound effects and configurable gesture sensitivity.

## Software architecture

The application is divided into independent modules with separate responsibilities for recognition, game logic, rendering, sound and user interaction.

```mermaid
flowchart TD
    A[Webcam] --> B[Frame processing]
    B --> C[Face tracking]
    B --> D[Hand and body tracking]
    B --> E[Person segmentation]

    F[Microphone] --> G[Offline speech recognition]

    C --> H[AR rendering]
    D --> I[Gesture recognition]
    G --> J[Game state]
    I --> J

    J --> K[Mahoraga adaptation]
    K --> J
    J --> H
    E --> H
    J --> L[Sound effects]

    H --> M[Game interface]
```

### Project structure

| Module | Responsibility |
|---|---|
| `main.py` | Application entry point and game loop |
| `frame_pipeline.py` | Shared camera data and segmentation |
| `mask_module.py` | Facial landmark detection and AR mask alignment |
| `gesture_module.py` | Hand gesture recognition |
| `motion_slash.py` | Movement-based slash recognition |
| `ashura_module.py` | Arrow and flame gesture recognition |
| `voice_module.py` | Offline speech recognition |
| `mahoraga_game.py` | Core game rules and adaptation |
| `difficulty.py` | Difficulty settings and neural network |
| `hard_round.py` | Advanced opponent state management |
| `arcade_hazards.py` | Enemy attacks, collision detection and HP |
| `domain_timer.py` | Domain Expansion timing |
| `scenery.py` | Dynamic environments |
| `domain_scene.py` | Virtual background and lighting |
| `hit_effects.py` | Visual hit effects |
| `decal_tracking.py` | Body-relative effect tracking |
| `display_panel.py` | Opponent rendering and game display |
| `menu_ui.py` | Menus and illustrated instructions |
| `localization.py` | Multilingual interface |
| `sound_effects.py` | Audio management |
| `game_config.py` | Configurable game and recognition parameters |

## Artificial intelligence

Mahoraga uses a lightweight neural network implemented using NumPy.

```text
Previous attack commands
         ↓
     8 inputs
         ↓
  12 hidden neurons
         ↓
     4 outputs
         ↓
Predicted attack direction
```

The network learns online from the player's previous attack commands. It attempts to predict the next attack and may counter it.

The implementation includes forward propagation, backpropagation, parameter updates and game-state integration without requiring PyTorch or TensorFlow.

## Game rules

The player starts with 20 HP.

Avoid the red attack zones and defeat Mahoraga before it adapts to your techniques.

| Difficulty | Enemy attacks | Random waiting interval |
|---|---|---|
| Easy | Lines and circles | 1–10 seconds |
| Medium | All attack types with prediction | 1–8 seconds |
| Hard | All attack types with advanced adaptation | 1–2 seconds |

On Easy and Medium, the player can win using combinations of slashes, Domain Expansion or Ashura.

On Hard, ordinary strategies are insufficient. The player must discover a special opportunity through observation and experimentation.

The exact solution is intentionally not disclosed.

### Available techniques

#### SLASH

The game recognizes four virtual slash directions:

- Horizontal
- Vertical
- Diagonal right
- Diagonal left

Vary your attacks, because Mahoraga adapts to repeated techniques.

#### Domain Expansion

![Domain Expansion gesture](guide_assets/domain.png)

1. Perform the hand seal.
2. Wait for the red background.
3. Say **Domain expansion**.

In full-body mode, the hand seal is simplified.

#### Ashura

![Ashura gesture](guide_assets/ashura.png)

1. Say **Open**.
2. Turn your torso slightly sideways.
3. Extend your left arm and position your right hand near your face.
4. Wait for the virtual arrow to appear.
5. Move your right hand away from your face to release the arrow.

Refer to the in-game illustrated guide for the seated-mode finger positions.

#### BOOST

After activating Ashura, show both open palms to the camera.

When the flame enhancement appears, perform the arrow gesture.

## Installation

### Requirements

- Python 3.12
- Git
- Webcam
- Microphone for voice commands
- Desktop operating system capable of running the required libraries

### Clone the repository

```bash
git clone https://github.com/artrokza-lang/sukuna-domain-expansion.git
cd sukuna-domain-expansion
```

### Windows

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

### Linux / macOS

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If you already have a Python 3.12 virtual environment, activate it instead of creating another one.

Depending on your operating system, PyAudio may require additional PortAudio system dependencies.

The bundled Vosk models allow speech recognition to work offline after dependencies are installed.

## Controls

| Key | Action |
|---|---|
| Esc / P | Game menu / pause |
| R | Restart |
| Q | Exit |
| A | Test Ashura activation |
| D | Test Domain Expansion with an active hand seal |

Additional commands and gesture illustrations are available in the game menu.

## Testing

Run the automated tests:

```bash
python -m unittest discover -v
```

Check source code syntax:

```bash
python -m compileall -q .
```

Check source code formatting:

```bash
python -m pip install -r requirements-dev.txt
python -m black --check .
```

Version 15 passed 118 automated tests under Python 3.12.

These tests cover gameplay logic, adaptation, timing, localization, graphical composition and interface components.

Real-world tracking performance depends on the webcam, lighting and hardware.

## Demonstrated engineering skills

This project demonstrates practical experience with:

- Modular software architecture.
- Object-oriented programming.
- Computer vision.
- Digital image processing.
- Vector mathematics and affine transformations.
- Real-time gesture recognition.
- Offline speech recognition.
- Neural networks and online learning.
- Finite-state machines.
- Game mechanics and event handling.
- Performance optimization.
- Automated testing.
- Multilingual user interfaces.
- Version control and technical documentation.
- AI-assisted software engineering.

## Contact

Email: [artrokza@gmail.com](mailto:artrokza@gmail.com)

---

# 🇯🇵 日本語

## プロジェクトについて

Sukuna Fight は、アニメ・漫画『呪術廻戦』に着想を得た実験的な拡張現実（AR）格闘ゲームです。

プレイヤーは通常のコントローラーを使用せず、ウェブカメラとマイクを通して、身体の動き、手のジェスチャー、音声によって操作します。

対戦相手の魔虚羅は、プレイヤーの攻撃パターンを学習し、適応する能力を持っています。

本プロジェクトは、コンピュータビジョン、人工知能、リアルタイム画像処理、およびゲーム開発の技術実験を目的としています。

## 免責事項

本プロジェクトは、非公式、無料、非商用の教育・実験目的のファンプロジェクトです。

『呪術廻戦』の原作者、出版社、制作会社、その他の権利者とは一切関係ありません。

原作のキャラクター、世界観、名称、および第三者の素材について、所有権を主張するものではありません。

商用利用を目的としていません。

正当な権利者から申し出があった場合、該当する素材を削除し、必要に応じてリポジトリ全体を削除する用意があります。

連絡先：[artrokza@gmail.com](mailto:artrokza@gmail.com)

## AIを活用した開発

本プロジェクトの開発には、ChatGPTなどのAIツールを使用しました。

AIは以下の作業を支援しました。

- プログラム開発とデバッグ。
- 実装方法の検討。
- コードの改善と最適化。
- グラフィック素材の生成と編集。
- 技術文書と自動テストの作成。

プロジェクトの企画、ゲームの仕様、実験、および継続的な改善は開発者が主導しました。

## 使用技術

| 技術 | 用途 |
|---|---|
| Python 3.12 | メインプログラミング言語 |
| OpenCV | リアルタイム映像処理 |
| MediaPipe | 顔、手、身体の追跡 |
| NumPy | 数値計算とニューラルネットワーク |
| Vosk | オフライン音声認識 |
| PyAudio | マイク入力 |
| RapidFuzz | 音声コマンドの近似照合 |
| Pillow | グラフィックとUI描画 |
| Pygame | 音響効果 |
| unittest | 自動テスト |
| Black | コード整形 |
| Visual Studio Code | 開発環境 |
| Git / GitHub | バージョン管理 |
| ChatGPT | AI開発支援 |

## 主な機能

- 顔へのリアルタイムARマスク。
- 手と身体のジェスチャー認識。
- オフライン多言語音声認識。
- 座位モードと全身モード。
- 3段階の難易度。
- 攻撃パターンを学習する魔虚羅。
- 戦闘によって変化する仮想背景。
- 身体に追従するヒットエフェクト。
- 炎、矢、爆発のアニメーション。
- マスクの調整機能。
- 英語、日本語、ロシア語のインターフェース。

## アーキテクチャ

```text
カメラ・マイク
       ↓
画像処理・音声認識
       ↓
ジェスチャー認識
       ↓
ゲーム状態管理
       ↓
魔虚羅の適応・攻撃予測
       ↓
AR描画・音響・ユーザーインターフェース
```

| モジュール | 機能 |
|---|---|
| `main.py` | メインゲームループ |
| `frame_pipeline.py` | カメラデータの共有 |
| `mask_module.py` | 顔のARマスク |
| `gesture_module.py` | 手のジェスチャー認識 |
| `motion_slash.py` | 斬撃認識 |
| `ashura_module.py` | 炎の矢と強化 |
| `voice_module.py` | 音声認識 |
| `mahoraga_game.py` | ゲームルールと適応 |
| `difficulty.py` | 難易度とニューラルネットワーク |
| `hard_round.py` | 高難易度の状態管理 |
| `arcade_hazards.py` | 敵の攻撃とHP |
| `scenery.py` | 仮想環境 |
| `menu_ui.py` | メニューと操作ガイド |
| `game_config.py` | 設定パラメータ |

## 魔虚羅の人工知能

NumPyを使用して、小規模なニューラルネットワークを実装しています。

ネットワーク構造は8入力、12隠れニューロン、4出力です。

プレイヤーの攻撃履歴を使用してオンライン学習を行い、次の攻撃を予測します。

PyTorchやTensorFlowを使用せず、学習アルゴリズムを実装しています。

## ゲームルール

プレイヤーの初期HPは20です。

赤色の攻撃領域を避けながら、魔虚羅が適応する前に倒してください。

| 難易度 | 攻撃内容 | 待機時間 |
|---|---|---|
| 簡単 | 線と円 | 1～10秒 |
| 普通 | 全攻撃と予測 | 1～8秒 |
| 難しい | 全攻撃と高度な適応 | 1～2秒 |

高難易度では、通常の戦略だけでは勝利できません。

特別な攻略方法は、プレイヤー自身で発見してください。

### 領域展開

![領域展開](guide_assets/domain.png)

1. 手で印を結びます。
2. 赤い背景が現れるまで待ちます。
3. 「領域展開」と言います。

全身モードでは印が簡略化されています。

### 炎の矢

![炎の矢](guide_assets/ashura.png)

1. 「開」と言います。
2. 身体を少し横に向けます。
3. 左腕を前に伸ばし、右手を顔の近くに置きます。
4. 矢が現れたら右手を顔から離します。

座位での指の位置については、ゲーム内の操作ガイドを参照してください。

### 強化 — BOOST

炎の矢を準備した後、両手のひらを開いてカメラに向けます。

炎が強化されたら、矢のジェスチャーを行ってください。

## インストールと実行

Python 3.12、Git、ウェブカメラが必要です。

音声操作にはマイクを使用します。

```bash
git clone https://github.com/artrokza-lang/sukuna-domain-expansion.git
cd sukuna-domain-expansion
```

### Windows

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

### Linux / macOS

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

既存のPython 3.12仮想環境がある場合は、その環境を使用できます。

OSによってはPyAudio用の追加システム依存関係が必要です。

## 操作

| キー | 操作 |
|---|---|
| Esc / P | メニュー・一時停止 |
| R | 再スタート |
| Q | 終了 |
| A | 炎の矢のテスト |
| D | 領域展開のテスト |

詳しいジェスチャーと音声コマンドはゲーム内のガイドを参照してください。

## テスト

```bash
python -m unittest discover -v
```

v15ではPython 3.12環境で118件の自動テストに合格しました。

実際の認識精度とフレームレートは、カメラ、照明、ハードウェアによって異なります。

## 技術的な経験

本プロジェクトは、モジュール設計、オブジェクト指向プログラミング、コンピュータビジョン、ニューラルネットワーク、リアルタイム画像処理、ゲーム開発、自動テスト、Git、およびAIを活用したソフトウェア開発の実践経験を示しています。

連絡先：[artrokza@gmail.com](mailto:artrokza@gmail.com)

---

# 🇷🇺 Русский

## О проекте

Sukuna Fight — экспериментальная AR-игра, вдохновлённая аниме и мангой «Магическая битва» (Jujutsu Kaisen).

Вместо традиционного игрового контроллера используются движения тела, жесты рук и голосовые команды, распознаваемые через веб-камеру и микрофон.

Главным противником является Махарага, способный обучаться, адаптироваться к действиям игрока и прогнозировать его следующие атаки.

Проект представляет собой практический эксперимент в области компьютерного зрения, искусственного интеллекта, дополненной реальности и разработки интерактивных приложений.

## Правовая информация

**Проект является бесплатным, неофициальным, некоммерческим и создан исключительно в образовательных и экспериментальных целях.**

Проект не связан с авторами, издателями, студиями и правообладателями франшизы Jujutsu Kaisen.

Я не претендую на авторские или исключительные права на оригинальных персонажей, названия, вымышленную вселенную и сторонние материалы, использованные или упомянутые в проекте.

Проект не предназначен для коммерческого использования.

В случае обоснованного обращения правообладателя я готов оперативно удалить соответствующие материалы или полностью удалить репозиторий, если это потребуется.

Электронная почта для связи: [artrokza@gmail.com](mailto:artrokza@gmail.com)

## Использование искусственного интеллекта

При разработке проекта использовались инструменты искусственного интеллекта, в том числе ChatGPT.

ИИ применялся для:

- Написания, отладки и рефакторинга программного кода.
- Поиска и анализа технических решений.
- Оптимизации производительности.
- Генерации и обработки графических материалов.
- Создания документации и автоматических тестов.

Концепция игры, требования, игровая механика, эксперименты и последовательное развитие проекта определялись разработчиком.

Репозиторий демонстрирует практическое применение современных инструментов разработки, включая AI-assisted software engineering — разработку программного обеспечения с использованием ИИ.

## Стек технологий

| Технология | Назначение |
|---|---|
| Python 3.12 | Основной язык программирования |
| OpenCV | Обработка видео в реальном времени |
| MediaPipe | Распознавание лица, кистей и тела |
| NumPy | Математические вычисления и нейросеть |
| Vosk | Офлайн-распознавание речи |
| PyAudio | Получение звука с микрофона |
| RapidFuzz | Нечёткое распознавание голосовых команд |
| Pillow | Работа с изображениями и графикой |
| Pygame | Аудиоэффекты |
| unittest | Автоматическое тестирование |
| Black | Форматирование программного кода |
| Visual Studio Code | Среда разработки |
| Git / GitHub | Контроль версий |
| ChatGPT | ИИ-поддержка разработки |

## Возможности игры

- AR-маска на лице пользователя.
- Распознавание жестов и движений тела.
- Голосовое управление без подключения к интернету.
- Режим сидя и режим полного роста.
- Три уровня сложности.
- Адаптация и прогнозирование атак Махарагой.
- Динамическое разрушение виртуального окружения.
- Визуальные следы игровых попаданий.
- Эффекты огня, стрелы и расширения территории.
- Настройка размеров и положения маски.
- Настройка громкости и чувствительности жестов.
- Русская, английская и японская локализации.
- Иллюстрированное руководство по игровым жестам.

## Архитектура приложения

Приложение имеет модульную архитектуру. Подсистемы компьютерного зрения, распознавания речи, игровой логики, искусственного интеллекта, графики и звука разделены.

```text
Веб-камера и микрофон
          ↓
Обработка изображения и звука
          ↓
Распознавание жестов и голосовых команд
          ↓
Управление игровым состоянием
          ↓
Адаптация и прогнозирование действий
          ↓
Графический интерфейс и звуковые эффекты
```

### Назначение модулей

| Файл | Назначение |
|---|---|
| `main.py` | Главный игровой цикл |
| `frame_pipeline.py` | Общая обработка кадра камеры |
| `mask_module.py` | Наложение AR-маски |
| `gesture_module.py` | Распознавание жестов рук |
| `motion_slash.py` | Распознавание разрезов |
| `ashura_module.py` | Механика Ашуры и усиления |
| `voice_module.py` | Распознавание речи |
| `mahoraga_game.py` | Правила игры и адаптация |
| `difficulty.py` | Уровни сложности и нейросеть |
| `hard_round.py` | Особая механика сложного уровня |
| `arcade_hazards.py` | Атаки Махараги, попадания и HP |
| `domain_timer.py` | Таймер территории |
| `scenery.py` | Изменение виртуального окружения |
| `domain_scene.py` | Виртуальный фон и освещение |
| `hit_effects.py` | Визуальные эффекты попаданий |
| `decal_tracking.py` | Привязка эффектов к движению тела |
| `display_panel.py` | Отрисовка Махараги |
| `menu_ui.py` | Интерфейс и инструкции |
| `localization.py` | Переключение языков |
| `sound_effects.py` | Звуковые эффекты |
| `game_config.py` | Настраиваемые параметры |

## Искусственный интеллект Махараги

В проекте реализована небольшая нейронная сеть на NumPy.

Структура сети:

```text
Входной слой: 8 нейронов
          ↓
Скрытый слой: 12 нейронов
          ↓
Выходной слой: 4 нейрона
```

Нейросеть получает информацию о предыдущих игровых атаках пользователя и прогнозирует следующую технику.

Обучение происходит непосредственно во время игры.

При разработке использовались прямое распространение сигнала, обратное распространение ошибки и обновление весов.

Нейросеть реализована без использования PyTorch и TensorFlow.

## Правила игры

Основная цель — победить Махарагу.

Игрок начинает с 20 HP. Необходимо избегать красных игровых зон и применять техники до того, как противник успеет адаптироваться.

### Уровни сложности

| Сложность | Возможности противника | Интервал ожидания |
|---|---|---|
| Лёгкая | Линии и круговые зоны | 1–10 секунд |
| Средняя | Все атаки и прогнозирование | 1–8 секунд |
| Сложная | Все атаки и расширенная адаптация | 1–2 секунды |

На лёгком и среднем уровнях победить можно с помощью комбинаций разрезов, расширения территории или Ашуры.

На сложном уровне обычные стратегии недостаточны. Игроку необходимо самостоятельно обнаружить особую возможность победы, наблюдая за поведением противника.

Точная стратегия намеренно не раскрывается.

## Игровые техники

### Разрезы — SLASH

Поддерживаются четыре направления виртуальных разрезов:

- Горизонтальное.
- Вертикальное.
- Диагональное вправо.
- Диагональное влево.

Следует чередовать направления, поскольку Махарага способен адаптироваться к повторяющимся действиям.

### Расширение территории

![Печать расширения территории](guide_assets/domain.png)

1. Сложите печать руками.
2. Дождитесь появления красного фона.
3. Произнесите «Расширение территории».

В режиме полного роста используется упрощённая печать.

### Стрела Ашуры

![Стрела Ашуры](guide_assets/ashura.png)

1. Произнесите «Отворись».
2. Слегка поверните корпус боком.
3. Выставьте левую руку вперёд.
4. Поднесите правую руку к лицу.
5. Дождитесь появления стрелы.
6. Плавно отведите правую руку от лица.

Положение пальцев для сидячего режима описано в иллюстрированном руководстве внутри игры.

### Усиление — BOOST

После голосовой активации Ашуры раскройте обе ладони перед камерой.

Когда на ладонях появится усиленное пламя, выполните жест стрелы.

## Установка и запуск

### Требования

- Python 3.12.
- Git.
- Веб-камера.
- Микрофон для голосового управления.
- Поддерживаемая настольная операционная система.

### Клонирование репозитория

```bash
git clone https://github.com/artrokza-lang/sukuna-domain-expansion.git
cd sukuna-domain-expansion
```

### Windows

```powershell
py -3.12 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

### Linux / macOS

```bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

Если виртуальное окружение Python 3.12 уже создано, достаточно активировать его. Заново создавать окружение не требуется.

В зависимости от операционной системы для PyAudio могут потребоваться дополнительные системные компоненты PortAudio.

В проект включены голосовые модели Vosk для русского, английского и японского языков.

После установки необходимых библиотек голосовое распознавание работает офлайн.

## Управление

| Клавиша | Действие |
|---|---|
| Esc / P | Меню или пауза |
| R | Перезапуск игры |
| Q | Выход |
| A | Тестовая активация Ашуры |
| D | Тест расширения территории при активной печати |

Полный перечень голосовых команд и жестов доступен во встроенном руководстве.

## Тестирование

Запуск автоматических тестов:

```bash
python -m unittest discover -v
```

Проверка синтаксиса:

```bash
python -m compileall -q .
```

Проверка форматирования:

```bash
python -m pip install -r requirements-dev.txt
python -m black --check .
```

Версия v15 успешно прошла 118 автоматических тестов в окружении Python 3.12.

Проверялись игровая логика, таймеры, распознавание игровых событий, визуальная композиция, локализация и адаптация противника.

Реальная производительность и точность распознавания зависят от оборудования, освещения и качества камеры.

## Демонстрируемые профессиональные навыки

Проект демонстрирует практический опыт в следующих областях:

- Программирование на Python.
- Объектно-ориентированное программирование.
- Модульная архитектура.
- Компьютерное зрение.
- Обработка цифровых изображений.
- Векторная математика и аффинные преобразования.
- Разработка систем реального времени.
- Машинное обучение и нейронные сети.
- Распознавание речи.
- Проектирование конечных автоматов.
- Разработка игровых механик.
- Оптимизация программного обеспечения.
- Автоматическое тестирование.
- Локализация пользовательских интерфейсов.
- Работа с Git и GitHub.
- Разработка программного обеспечения с использованием инструментов ИИ.

## Контакты

Email: [artrokza@gmail.com](mailto:artrokza@gmail.com)

---

**Non-commercial fan project | 非商用ファンプロジェクト | Некоммерческий фан-проект**
