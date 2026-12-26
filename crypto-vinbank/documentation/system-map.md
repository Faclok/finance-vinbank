# Схемы системы

Общие схемы — стопка, рукопожатие, сборка, путь прошивки — в [схемах finance-vinbank](../../documentation/system-map.md). Здесь только крипто-банка.

## 1. Общая картина

```mermaid
flowchart LR
    user(["Пользователь"]) -->|"адреса, ключ на чтение,<br/>ручные остатки"| srv

    subgraph net["Интернет"]
        direction TB
        chain["Обозреватель Bitcoin<br/>остаток на адресах"]
        bybit["Bybit<br/>BTC/USDT,<br/>остаток на бирже"]
        cbr["Зеркало ЦБ<br/>курс доллара"]
    end

    chain -->|"сколько BTC"| srv
    bybit -->|"курс BTC"| srv
    cbr -->|"курс доллара"| srv

    srv[("Сервер пользователя<br/>адреса и ключи остаются здесь")]
    srv -->|"количество, курсы<br/>без адресов"| cry["crypto-vinbank<br/>считает и показывает"]
    cry -->|"asset.value<br/>83 278,17 ₽"| fin["finance-vinbank<br/>капитал"]
```

## 2. Расчёт внутри банки

```mermaid
flowchart LR
    a["Холодный<br/>0,015 BTC"] --> sum(("Сумма"))
    b["Телефон<br/>0,005 BTC"] --> sum
    sum -->|"0,02 BTC"| m1(("×"))
    r1["BTC/USDT, Bybit<br/>49 358,80"] --> m1
    m1 -->|"987,18 USDT"| m2(("×"))
    r2["USDT/RUB: ЦБ 81,9040 + 3 %<br/>84,36 ₽"] --> m2
    m2 --> total["Если продать сейчас<br/>83 278,17 ₽"]
```

## 3. Модули и события

```mermaid
flowchart LR
    srv[("Сервер<br/>Sync API")] --> sync["Sync-клиент<br/>ядро"]
    sync -->|"остатки, курсы"| p["portfolio<br/>расчёт"]
    btn[buttons] -->|refresh| sync
    btn -->|"screen.next, screen.prev<br/>privacy.toggle"| tft
    p -->|portfolio.updated| tft["tft-display<br/>сумма, остаток, курсы"]
    p -->|portfolio.updated| bar["trend-bar<br/>рост или падение"]
    p -->|asset.value| stack["Порты стопки"]
```

## 4. Одно обновление

```mermaid
sequenceDiagram
    autonumber
    participant X as Bybit, зеркало ЦБ, обозреватель
    participant S as Сервер
    participant C as crypto-vinbank
    participant F as finance-vinbank

    loop По расписанию фидов
        S->>X: Курсы, остатки
        X-->>S: Данные
        S->>S: Кладёт в кэш с отметкой времени
    end
    loop Раз в минуту
        C->>S: GET /feeds/crypto.rates
        S-->>C: Курсы из кэша
        C->>C: Остаток × BTC/USDT × USDT/RUB
        C->>C: Обновляет экран и шкалу
        C->>F: DATA asset.value 83 278,17 RUB
        F->>F: Капитал = счета + 83 278,17 ₽
    end
```

## 5. Что показать, если данных не хватает

```mermaid
stateDiagram-v2
    fresh: Свежие данные — обычный экран
    stale: Курс устарел — серая сумма и её время
    empty: Данных ещё не было — «жду сервер»

    [*] --> empty: первое включение
    [*] --> stale: включение, в памяти есть прошлая сумма
    empty --> fresh: пришли курсы и остатки
    stale --> fresh: связь вернулась
    fresh --> stale: курсу больше 5 минут
```

В стопку `asset.value` уходит только из состояния «свежие данные».
