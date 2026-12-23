# Схемы системы

Словарь и правила описаны в [концепции](concept.md). Схемы рукопожатия, состояний порта и транзита — в документе [«Стыковка и протокол стопки»](stack-protocol.md). Привязка банки к серверу и цикл синхронизации — в [Sync API](sync-api.md). Сборка и прошивка с сайта — в документе [«Прошивка»](firmware.md). Железо — распиновка, стык, питание и компоновка внутри банки — в [схемах сборки](../hardware/README.md).

## 1. Общая картина

Пользователь прошивает банки и вводит данные на своём сервере — в интернете или в локальной сети. Сервер сам забирает курсы. Банка с Wi-Fi работает шлюзом для остальных, а результаты банки передают друг другу по контактам стопки.

```mermaid
flowchart LR
    user(["Пользователь"]) --> web["Веб-интерфейс"]
    user --> flash["Страница прошивки"]
    web --> srv[("Сервер<br/>домен или локальная сеть<br/>Sync API, фиды")]
    flash --> srv

    cbr["Зеркало ЦБ РФ<br/>курсы валют"] -.->|"currency.rates"| srv

    subgraph stack["Стопка банок"]
        direction BT
        fin["finance-vinbank<br/>№0, голова, шлюз"]
        mid["метеобанка<br/>№1, без Wi-Fi"]
        cry["crypto-vinbank<br/>№2, отдельный проект"]
        fin <-->|контакты| mid
        mid <-->|контакты| cry
    end

    flash -.->|"USB: прошивка и настройки"| fin
    srv <-->|"Wi-Fi"| fin
    mid -.->|"NET через шлюз: данные с сервера"| fin
    cry -.->|"asset.value транзитом через №1"| fin
```

## 2. Из чего состоит система

Банки собираются из модулей, модули сделаны по стандарту тары. Сервер реализует Sync API и про конкретные банки не знает.

```mermaid
flowchart TB
    subgraph banks["Банки — устройства"]
        direction LR
        fin["finance-vinbank<br/>личные финансы"]
        cry["crypto-vinbank<br/>отдельный проект"]:::future
        meteo["meteo-bank<br/>метеостанция"]:::future
    end

    subgraph modules["Модули — библиотеки PlatformIO"]
        direction LR
        subgraph native["Нативные"]
            power[power]
            display[oled-display]
            ring[led-ring]
            buttons[buttons]
            buzzer[buzzer]
        end
        subgraph sensors["Датчики"]
            light[light-sensor]
            temp[temp-sensor]
        end
        subgraph logic["Логика"]
            budgets[budgets]
            reminders[reminders]
            networth[net-worth]
        end
    end

    subgraph core["Тара — bank-core"]
        direction LR
        mech["Механика<br/>корпус, крышка, дно"]
        dock["Плата стыковки<br/>контакты, шина питания"]
        fw["Ядро прошивки<br/>стопка, транзит, шлюз, Sync-клиент"]
        spec["Спецификации<br/>протокол, темы, Sync API"]
    end

    server["bank-server<br/>веб-интерфейс, Sync API, фиды, прошивка"]

    banks -->|"platformio.ini: модули и версии<br/>bank.yaml: пины и настройки"| modules
    modules -->|"сделаны по стандарту"| core
    server -->|"реализует Sync API"| spec

    classDef future stroke-dasharray: 5 5,opacity:0.7
```

## 3. Что внутри одной банки

Обязательная часть одинакова для всех банок. Всё остальное создатель решает сам.

```mermaid
flowchart TB
    up["Порт ВВЕРХ — крышка<br/>DATA · +5V · GND"]

    subgraph can["Банка"]
        direction TB
        subgraph required["Обязательно — по стандарту"]
            direction LR
            dock["Плата стыковки<br/>светодиод, защита"]
            core["ESP32-S3 + ядро bank-core<br/>протокол, транзит, Sync"]
        end
        subgraph own["На усмотрение создателя"]
            direction LR
            mods["Модули и датчики"]
            batt["Аккумулятор"]:::optional
            logic["Своя логика"]
        end
        ant["Антенна вне металла"]
    end

    down["Порт ВНИЗ — дно<br/>DATA · +5V · GND"]

    up <-->|"DATA: UART 2"| core
    core <-->|"DATA: UART 1"| down
    up ===|"+5V и GND насквозь"| down
    core --> dock
    core <--> mods
    core --- logic
    core --- ant
    batt -.-> core

    classDef optional stroke-dasharray: 5 5
```

## 4. Стопка: данные идут через промежуточную банку

Метеобанка ничего не знает про `asset.value`, но передаёт эту тему дальше: транзит обязателен для всех. Питание идёт по шине от банки с USB-входом.

```mermaid
flowchart BT
    usb(["USB 5V"]) --> fin
    fin["№0 finance-vinbank — голова<br/>подписана: asset.value<br/>не горит"]
    mid["№1 метеобанка<br/>свои темы: weather.*<br/>горит"]:::lit
    cry["№2 crypto-vinbank<br/>отдельный проект<br/>публикует: asset.value<br/>горит"]:::lit

    fin <-->|"DATA · шина +5V"| mid
    mid <-->|"DATA · шина +5V"| cry

    cry -. "asset.value = 153 000 ₽" .-> mid
    mid -. "транзит" .-> fin

    classDef lit stroke-width:3px
```

## 5. Банка личных финансов: модули, события, стопка и сервер

Внутри банки модули общаются через события. Снаружи данные приходят с сервера и из стопки.

```mermaid
flowchart LR
    srv[("Сервер<br/>Sync API")] -->|"счета, бюджеты, платежи"| sync
    sync["Sync-клиент<br/>ядро"] --> bus((События<br/>внутри банки))
    stackin["Стопка<br/>asset.value"] --> bus
    buttons[buttons] -->|"expense.entered"| bus

    bus --> budgets[budgets]
    bus --> networth["net-worth<br/>счета + активы"]
    bus --> reminders[reminders]
    bus -->|"expense.entered"| sync

    budgets -->|"budget.warning<br/>budget.exceeded"| out((События))
    networth -->|"networth.updated"| out
    reminders -->|"payment.due"| out

    out --> ring["led-ring<br/>цвет статуса"]
    out --> display["oled-display<br/>капитал, остаток, платёж"]
    out --> buzzer["buzzer<br/>сигнал"]
    out --> stackout["Стопка<br/>budget.status"]
```

## 6. Как пользователь собирает банку

```mermaid
flowchart TD
    pick["Выбрать банку<br/>открыть репозиторий"] --> bom["Купить детали<br/>по спискам модулей"]
    bom --> tara["Собрать тару<br/>вскрыть банку, вставка дна, крышка, плата стыковки"]
    tara --> solder["Спаять модули и датчики<br/>по схемам"]
    solder --> test{"Модуль работает<br/>на примере?"}
    test -->|нет| fix[Проверить пайку и схему] --> test
    test -->|да| params["Страница прошивки на своём сервере<br/>банка, версия, Wi-Fi или стопка, параметры"]
    params --> flash["Прошить по USB из браузера<br/>токен и адрес сервера записываются сами"]
    flash --> close[Закрыть банку]
    close --> stack["Поставить в стопку"]
    stack --> lit{"Загорелась?"}
    lit -->|да| ok["Банка в цепи"]
    lit -->|нет| check["Проверить контакты<br/>и версию протокола"] --> stack
```

## 7. Как появляется новый модуль

```mermaid
flowchart TD
    need[Банке нужна новая функция или датчик] --> exists{Есть подходящий модуль?}
    exists -->|да| add["Добавить в bank.yaml<br/>указать пины и настройки"]
    exists -->|нет| reuse{Пригодится другим банкам?}
    reuse -->|да| newmod["Новый репозиторий module-имя<br/>паспорт, схема, драйвер, пример"]
    reuse -->|"нет, только этой банке"| glue["Своя логика внутри банки"]
    glue -.->|"повторилась во второй банке"| newmod
    newmod --> add
```

## 8. Путь прошивки: от репозиториев до банки

```mermaid
flowchart LR
    subgraph repos["Репозитории"]
        direction TB
        core[bank-core]
        mods["module-*"]
        bank["finance-vinbank<br/>platformio.ini + bank.yaml"]
    end

    repos -->|"тег версии"| ci["CI: сборка PlatformIO<br/>проверка bank.yaml"]
    ci -->|"firmware.bin, manifest.json"| rel["Релиз"]
    rel -->|"скачивает или загружают вручную"| srv[("Сервер пользователя")]
    srv --> page["Страница прошивки<br/>выбор параметров"]
    page -->|"Web Serial: прошивка + настройки"| can["Банка"]
```
