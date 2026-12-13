# Деплой CareerPilot в AWS

Статус: **розгорнуто й перевірено 2026-12-13.** `/health` і `/ask` відповідали з інтернету по HTTPS.

## 1. Архітектура

```text
Інтернет --HTTPS(443)--> [ EC2 c7i-flex.large, eu-north-1 ]
                          Caddy (HTTPS; пускає лише /health і /ask)
                            |
                          api (FastAPI) --> db (Postgres + pgvector)
                            |           --> redis
                            |           --> embeddings (TEI)
                            v
                          Gemini API (зовнішній)
```

Чому одна машина: просто й дешево для пет-проєкту.
Ризик: єдина точка відмови (впаде машина, впаде все; база на тому ж диску).
Для продакшену: база в RDS, кілька екземплярів застосунку за балансувальником, свій домен, авторизація.

## 2. Що захищено

- MFA на AWS Builder ID; Free plan (кнопку Upgrade не натискати); Zero-Spend Budget (лише повідомляє, ліміту не ставить).
- Security group: 22 лише з моєї IP; 80 і 443 для всіх; решта закрита.
- `docker-compose.prod.yaml`: порти db, redis, embeddings не публікуються; api лише на `127.0.0.1:8000`.
- Caddy: назовні тільки `/health` і `/ask`; `/docs`, `/llm/*`, `/chat`, `/agent/*`, `/usage`, `/documents` дають 404.
- `/ask`: ліміт 10 запитів на хвилину з IP і денний бюджет.
- Секрети в `.env` на сервері (`chmod 600`), у git їх нема; пароль Postgres випадковий.
- Код на сервер через read-only deploy key.

## 3. Ціна (eu-north-1)

| Що | Ціна | Примітка |
|---|---|---|
| c7i-flex.large (2 CPU, 4 ГБ) | $0.0908/год | t3.medium на Free plan недоступний |
| Диск gp3 25 ГБ | ~$2/міс | платиться і коли машина зупинена |
| Публічна IPv4 | ~$3-4/міс при 24/7 | не перевірено |
| Кредити | $100, Free plan до 2027-06-12 | |

24/7 на $100 це лише ~46 днів, тому машину вмикати тільки на час демо.

## 4. Деплой з нуля

1. EC2: Ubuntu 24.04, c7i-flex.large, 25 ГБ gp3, ключ ED25519 (`.pem` лише в себе), SSH з My IP.
2. `sudo apt update && sudo apt install -y docker.io docker-compose-v2 docker-buildx`
3. `sudo usermod -aG docker ubuntu`, перезайти.
4. `ssh-keygen -t ed25519 -f ~/.ssh/github_deploy -N ""`, публічний ключ у GitHub Deploy keys (без запису).
5. `git clone` з цим ключем.
6. `.env`: `POSTGRES_PASSWORD`, `GEMINI_API_KEY`, `SITE_ADDRESS=<IP-з-дефісами>.sslip.io` (за бажанням `LANGFUSE_*`).
7. Відкрити 80 і 443 у security group.
8. `docker compose -f docker-compose.prod.yaml up -d --build`
9. `docker compose -f docker-compose.prod.yaml run --rm api alembic upgrade head`
10. Перевірити `https://<адреса>/health` і `/ask`.

## 5. Щоденна робота

- Увімкнути: Instance state -> Start. IP нова, тому:
  `sed -i "s/^SITE_ADDRESS=.*/SITE_ADDRESS=НОВА-IP.sslip.io/" .env && docker compose -f docker-compose.prod.yaml up -d`
- Оновити код: `git pull && docker compose -f docker-compose.prod.yaml up -d --build`
- Вимкнути: Instance state -> **Stop** (не Terminate).
- Прибрати назовсім: Terminate, перевірити, що диск (volume) видалений, і Billing.
- Якщо SSH дає timeout: змінилась домашня IP, оновити правило SSH на My IP.

## 6. Відкрите

- `/ask` публічний без авторизації: захищають лише ліміт і денний бюджет.
- Резервних копій бази нема (`pg_dump`).
- Моніторингу й алертів на `/health` нема.
- Постійної адреси нема (Elastic IP або свій домен коштують грошей).
- sslip.io сторонній безкоштовний сервіс.