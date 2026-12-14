"""Localized menu labels. Spoken commands use the same wording."""

MENU = {
    "title": ("Главное меню", "Main menu", "メインメニュー"),
    "start": ("Начать игру", "Start game", "ゲーム開始"),
    "settings": ("Настройки", "Settings", "設定"),
    "guide": (
        "Доступные команды и комбинации",
        "Available commands and combinations",
        "使用できるコマンドと組み合わせ",
    ),
    "exit": ("Выйти из игры", "Exit game", "ゲーム終了"),
    "pause": ("Пауза", "Pause", "一時停止"),
    "round_menu": ("Меню", "Menu", "メニュー"),
    "close_guide": ("Закрыть", "Close", "閉じる"),
    "resume": ("Продолжить игру", "Resume game", "ゲーム再開"),
    "main": ("Вернуться в главное меню", "Return to main menu", "メインメニューに戻る"),
    "back": ("Назад", "Back", "戻る"),
    "next": ("Далее", "Next", "次へ"),
    "classic": ("Сидя", "Seated", "座ってプレイ"),
    "full_body": ("В полный рост", "Full body", "全身モード"),
    "mode": ("Выберите режим", "Choose mode", "モードを選択"),
    "difficulty": ("Выберите сложность", "Choose difficulty", "難易度を選択"),
    "easy": ("Лёгкий", "Easy", "簡単"),
    "medium": ("Средний", "Medium", "普通"),
    "hard": ("Сложный", "Hard", "難しい"),
    "predicted_counter": (
        "Контратака: удар предсказан",
        "Counter: predicted move",
        "予測による反撃",
    ),
    "adapted_counter": ("Контратака: адаптация", "Counter: adaptation", "適応による反撃"),
    "language": ("Выбрать язык", "Choose language", "言語を選択"),
    "begin": ("Начать раунд", "Begin round", "ラウンド開始"),
    "volume_up": ("Увеличить громкость", "Volume up", "音量を上げる"),
    "volume_down": ("Уменьшить громкость", "Volume down", "音量を下げる"),
    "strict_up": ("Увеличить строгость", "Strictness up", "判定を厳しくする"),
    "strict_down": ("Уменьшить строгость", "Strictness down", "判定を緩くする"),
    "adapted_pause": ("Махарага адаптировался", "Mahoraga has adapted", "魔虚羅は適応した"),
    "ashura": ("Отворись", "Open", "開"),
    "domain": ("Расширение территории", "Domain expansion", "領域展開"),
}


def menu_text(lang, key):
    return MENU[key][{"ru": 0, "en": 1, "ja": 2}.get(lang, 0)]


GUIDE = {
    "ru": [
        (
            "Цель и правила",
            [
                "Победи Махарагу. У тебя 20 HP. Избегай красных игровых зон; полноэкранную зону можно отразить игровым жестом.",
                "Махарага адаптируется к использованным техникам. На лёгком и среднем: 10 зачтённых разрезов подряд, минимум 2 направления, интервал менее 3 с — победа. Неудачная серия даёт иммунитет к использованным типам.",
                "На лёгком и среднем территория побеждает до адаптации: 20 с после первого разреза; 10 с при адаптации к 3 типам. Усиленная Ашура побеждает сразу; обычная требует второй в течение 10 с после вспышки.",
                "После победы можно начать заново с изначальным или адаптированным Махарагой. За раунд доступны 2 паузы; после второй он адаптируется.",
            ],
        ),
        (
            "Клавиши и голос",
            [
                "Esc / P — пауза или продолжение; кнопка Пауза также доступна мышью. Q — выход; R — новый раунд.",
                "A — тестовая активация Ашуры; D — тест территории при активной печати.",
                "Голос: «Пауза», «Продолжить игру», «Вернуться в главное меню», «Выйти из игры», «Доступные команды и комбинации». Названия кнопок меню также можно произнести.",
                "«Отворись» — активирует Ашуру; «Расширение территории» — подтверждает ранее показанную печать.",
            ],
        ),
        (
            "Жесты и комбинации",
            [
                "SLASH: горизонтальное, вертикальное и два диагональных направления виртуального жеста. Печать: сидя — Энматэн (безымянные пальцы подняты, мизинцы согнуты); в полном росте — сблизить ладони.",
                "Ашура: «Отворись» + виртуальная поза стрелы. В полном росте форма пальцев не проверяется. BOOST: две открытые ладони в активном режиме.",
                "Территория: сначала печать, затем голосовая команда. Ашура: голос и поза; необязательный BOOST. Все действия выполняются в свободном пространстве без резких движений.",
            ],
        ),
        (
            "Команды меню",
            [
                "«Начать игру», «Настройки», «Сидя», «В полный рост», «Начать раунд», «Назад», «Далее».",
                "«Выбрать язык», «Увеличить громкость», «Уменьшить громкость», «Увеличить строгость», «Уменьшить строгость».",
                "Команды действуют только на соответствующих экранах меню. В паузе доступны переход в справочник, продолжение, главное меню и выход.",
            ],
        ),
    ],
    "en": [
        (
            "Goal and rules",
            [
                "Defeat Mahoraga. You have 20 HP. Avoid red game zones; an on-screen gesture can deflect the full-screen zone.",
                "Mahoraga adapts to techniques. On easy and medium, ten consecutive accepted slashes, at least two directions, less than three seconds apart, win. Failed sequences confer immunity to used types.",
                "On easy and medium, domain wins before adaptation: 20 s after the first slash, or 10 s after three types adapt. Boosted Ashura wins immediately; ordinary Ashura requires a second within 10 s after the flash.",
                "After victory choose original or adapted Mahoraga. Two pauses per round; after the second resume Mahoraga adapts.",
            ],
        ),
        (
            "Keyboard and voice",
            [
                "Esc / P — pause or resume; click Pause to open the menu. Q — exit; R — new round.",
                "A — test Ashura; D — test domain with an active sign.",
                "Say: Pause, Resume game, Return to main menu, Exit game, Available commands and combinations. Menu button labels are voice commands too.",
                "Open — arm Ashura; Domain expansion — confirm the sign.",
            ],
        ),
        (
            "Gestures and combinations",
            [
                "SLASH: horizontal, vertical, and two diagonal virtual gesture directions. Sign: seated Enmaten pose (ring fingers raised, pinkies curled); palms together in full-body mode.",
                "Ashura: say Open, then use the virtual arrow pose; full-body mode does not require finger shapes. BOOST: two open palms while armed.",
                "Domain: sign then voice command. Ashura: voice and pose, optional BOOST. Keep a clear space and avoid abrupt movements.",
            ],
        ),
        (
            "Menu commands",
            [
                "Start game, Settings, Seated, Full body, Begin round, Back, Next.",
                "Choose language, Volume up, Volume down, Strictness up, Strictness down.",
                "Commands work on the appropriate menu screens.",
            ],
        ),
    ],
    "ja": [
        (
            "目的とルール",
            [
                "魔虚羅を倒そう。体力は20。赤いゲーム領域を避ける。全画面の領域はジェスチャーで反射できる。",
                "魔虚羅は技に適応する。簡単・普通では10回連続、2種類以上、間隔3秒未満で勝利。失敗すると使用した種類に適応する。",
                "簡単・普通では領域展開は適応前に勝利。最初の斬撃から20秒、3種類に適応すると10秒。強化した炎の矢は即勝利。通常の矢は白い光の後10秒以内に2回目が必要。",
                "勝利後は元の魔虚羅か適応済みの魔虚羅を選ぶ。1ラウンドで2回まで一時停止できる。",
            ],
        ),
        (
            "キーと音声",
            [
                "Esc / P：一時停止・再開。Q：終了、R：新しいラウンド。",
                "A：炎の矢のテスト。D：印が有効なとき領域展開のテスト。",
                "一時停止、ゲーム再開、メインメニューに戻る、ゲーム終了、使用できるコマンドと組み合わせ。ボタンの名前を声で言う。",
                "「開」で炎の矢を準備し、「領域展開」で印を確認する。",
            ],
        ),
        (
            "ジェスチャーと組み合わせ",
            [
                "斬撃：水平、垂直、斜めの4方向の仮想ジェスチャー。印：座位は従来の印、全身モードは両手を近づける。",
                "炎の矢：「開」と仮想ポーズ。全身モードでは指の形は不要。強化：準備中に両手のひらを開く。",
                "領域展開：印と音声。炎の矢：音声とポーズ、任意の強化。安全な空間でゆっくり動く。",
            ],
        ),
        (
            "メニューコマンド",
            [
                "ゲーム開始、設定、座ってプレイ、全身モード、ラウンド開始、戻る、次へ。",
                "言語を選択、音量を上げる、音量を下げる、判定を厳しくする、判定を緩くする。",
                "対応するメニュー画面で使用できる。",
            ],
        ),
    ],
}

SETUP_GUIDE = {
    "ru": (
        "Подгонка маски и камеры",
        [
            "Клавиши 1–4 меняют ширину и высоту маски. Клавиши 5–8 сдвигают её. Enter сохраняет, R сбрасывает, S пропускает настройку.",
            "После настройки маски есть 3 секунды до старта. В полном росте встань по белому контуру так, чтобы камера видела голову и голени.",
        ],
    ),
    "en": (
        "Mask and camera setup",
        [
            "Keys 1–4 resize the mask. Keys 5–8 move it. Enter saves, R resets, and S skips.",
            "After fitting the mask, the round starts in three seconds. In full-body mode, use the white outline to keep your head and shins in frame.",
        ],
    ),
    "ja": (
        "マスクとカメラの調整",
        [
            "1～4はサイズ調整、5～8は位置調整。Enterで保存、Rでリセット、Sでスキップ。",
            "マスク調整後は3秒で開始。全身モードでは白い輪郭に合わせ、頭とすねを画面に入れる。",
        ],
    ),
}
for language, page in SETUP_GUIDE.items():
    GUIDE[language].append(page)

DIFFICULTY_GUIDE = {
    "ru": (
        "Сложность",
        [
            "Лёгкий: линии и круги, ожидание 1–10 секунд.",
            "Средний: все зоны, ожидание 1–8 секунд. Махарага учится предсказывать следующий тип разреза. Верный прогноз вызывает гарантированную контратаку на 3 HP.",
            "Сложный: ожидание 1–2 секунд. Дополнительно любой разрез адаптированного типа вызывает гарантированную контратаку. При новом раунде прогнозы начинают обучаться заново.",
        ],
    ),
    "en": (
        "Difficulty",
        [
            "Easy: lines and circles, 1–10 second wait.",
            "Medium: all zones, 1–8 second wait. The opponent learns to predict the next virtual slash type. A correct prediction triggers a guaranteed 3 HP counter.",
            "Hard: 1–2 second wait. An adapted slash type also triggers a guaranteed counter. Prediction learning resets each round.",
        ],
    ),
    "ja": (
        "難易度",
        [
            "簡単：線と円。待機時間は1～10秒。",
            "普通：全ての領域。待機時間は1～8秒。斬撃の種類を学習し、予測が当たると3 HPの反撃。",
            "難しい：待機時間は1～2秒。適応済みの斬撃にも反撃。新しいラウンドで予測学習をリセット。",
        ],
    ),
}
for language, page in DIFFICULTY_GUIDE.items():
    GUIDE[language].append(page)

# Insert technique pages before the menu commands. Images are deliberately
# separate from the text so all three languages share the same illustrations.
GUIDE_IMAGES = {3: "ashura.png", 4: "domain.png"}
TECHNIQUE_GUIDE = {
    "ru": [
        (
            "Стрела Ашуры",
            [
                "Скажи «Отворись». Слегка поверни корпус боком; левую руку вытяни вперёд, правую поднеси к лицу.",
                "Сидя: на левой руке большой палец вниз, указательный и средний выпрямлены, безымянный и мизинец согнуты. На правой — выпрями указательный и безымянный, средний и мизинец согни, сблизь кончики вытянутых пальцев.",
                "В полный рост: форму пальцев проверять не нужно. Дождись появления стрелы, затем плавно отведи правую кисть от лица.",
            ],
        ),
        (
            "Расширение территории",
            [
                "Сидя: подними обе руки перед грудью, сблизь их. На обеих кистях безымянные пальцы выпрямлены вверх, мизинцы согнуты. Ладони повёрнуты друг к другу, а не к камере.",
                "В полный рост: достаточно близко соединить ладони перед собой; сложная форма пальцев не нужна.",
                "Дождись красного фона, затем произнеси «Расширение территории».",
            ],
        ),
        (
            "Усиление пламени — BOOST",
            [
                "Сначала произнеси «Отворись». Пока Ашура готовится, выставь обе руки перед собой.",
                "Раскрой пальцы обеих рук и поверни ладони к камере. Обе кисти должны быть целиком видны.",
                "Когда появится BOOST и огонь на ладонях, прими позу стрелы Ашуры. Усиление сохранится до выстрела.",
            ],
        ),
    ],
    "en": [
        (
            "Ashura arrow",
            [
                "Say Open. Turn your torso slightly sideways; extend your left arm and bring your right hand near your face.",
                "Seated: left thumb down, index and middle extended, ring and little fingers curled. Right: index and ring fingers extended with tips close; middle and little fingers curled.",
                "Full body: finger shapes are not required. Wait for the arrow to appear, then gently move the right hand away from your face.",
            ],
        ),
        (
            "Domain expansion",
            [
                "Seated: bring both hands together in front of your chest. Straighten both ring fingers upward and curl both little fingers. Palms face each other, not the camera.",
                "Full body: simply bring your palms very close together in front of you.",
                "Wait for the red background, then say Domain expansion.",
            ],
        ),
        (
            "Flame enhancement — BOOST",
            [
                "First say Open. While Ashura is armed, extend both hands in front of you.",
                "Spread your fingers and face both open palms toward the camera. Keep both hands visible.",
                "When BOOST and flames appear, move into the arrow pose. Boost remains active until the shot.",
            ],
        ),
    ],
    "ja": [
        (
            "炎の矢",
            [
                "「開」と言い、体を少し横に向け、左腕を前に伸ばし、右手を顔の近くに置く。",
                "座位：左手は親指を下に向け、人差し指と中指を伸ばし、薬指と小指を曲げる。右手は人差し指と薬指を伸ばして先端を近づけ、中指と小指を曲げる。",
                "全身モードでは指の形は不要。矢が現れたら右手を顔からゆっくり離す。",
            ],
        ),
        (
            "領域展開",
            [
                "座位：胸の前で両手を近づけ、両方の薬指を上に伸ばし、小指を曲げる。手のひらを互いに向ける。",
                "全身モードでは、体の前で両手のひらを近づけるだけでよい。",
                "赤い背景が現れたら「領域展開」と言う。",
            ],
        ),
        (
            "炎の強化 — BOOST",
            [
                "まず「開」と言い、準備中に両手を前に出す。",
                "指を開き、両手のひらをカメラに向ける。両手全体を映す。",
                "BOOST と炎が現れたら矢のポーズを取る。発射まで強化が続く。",
            ],
        ),
    ],
}
for language, pages in TECHNIQUE_GUIDE.items():
    GUIDE[language][3:3] = pages
