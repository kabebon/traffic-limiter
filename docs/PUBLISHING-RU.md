# Публикация на GitHub

## 1. Авторство и разрешение

Оригинал: https://github.com/kabebon/traffic-limiter. Создайте **Fork**, чтобы сохранить авторство и связь с оригиналом; не выдавайте проект за полностью собственную разработку. GitHub разрешает форк публичного репозитория в рамках своего сервиса, но это не даёт автоматически права распространять отдельные архивы и контейнерные образы. Согласуйте с автором разрешение на производную версию и релизы. См. [NOTICE](../NOTICE.md).

Пакет — локальный кандидат для подготовки форка. Не прикрепляйте весь ZIP к публичному релизу до разрешения. Исходный commit SHA предоставленного архива неизвестен; сравнивайте изменения с выбранной ревизией upstream, не затирайте более новые исправления.

## 2. Настройки репозитория

- Имя: `remnawave-traffic-limiter-v3` (форк оригинала, при желании переименовать).
- About: `Standalone traffic limiter for Remnawave 3.x: separate WhiteList quotas and unlimited Basic VPN traffic. Docker deployment; no bot required.`
- Topics: `remnawave`, `traffic-limiter`, `whitelist`, `vpn`, `docker`, `golang`, `xray`, `egames`.
- Первый тег: `v1.0.0-rc.1` (pre-release). Стабильный `v1.0.0` только после CI, приёмочных тестов и получения разрешения автора.

## 3. Перенос файлов в форк

На GitHub откройте оригинал и нажмите Fork. На отдельной локальной машине (не рабочий сервер VPN) клонируйте свой форк. В командах `YOUR_LOGIN` замените на фактическое имя аккаунта. Используйте SSH с настроенным ключом или GitHub CLI/credential manager; не вставляйте токен в URL.

```bash
unzip traffic-limiter-github-release-v1.0.0-rc.1.zip -d ./release-staging
git clone https://github.com/YOUR_LOGIN/remnawave-traffic-limiter-v3.git
cd remnawave-traffic-limiter-v3
git remote add upstream https://github.com/kabebon/traffic-limiter.git
git fetch upstream
git switch -c v3-compatibility
# Compare before applying; inspect differences against your actual upstream checkout.
diff -ru --exclude=.git . ../release-staging/traffic-limiter || true
```

После проверки и решения конфликтов перенесите согласованные файлы. Если выбранная база соответствует архиву, можно использовать:

```bash
cp -a ../release-staging/traffic-limiter/. ./
git status --short
git add -A
python3 scripts/check-public.py
git diff --cached --stat
git diff --cached --check
git diff --cached
```

Проверьте полный staged diff и историю. Скрипт проверяет типичные секреты и запрещённые файлы, но не гарантирует обнаружение всех утечек. Не добавляйте .env, data, SQLite, бэкапы, логи, действующие токены, реальные UUID и домены. Включите secret scanning/push protection при наличии. Если обнаружен опубликованный секрет, сначала отзовите/смените его, затем очистите историю; простого удаления из текущей ветки недостаточно.

```bash
git commit -m "Add Remnawave v3 compatibility and release tooling"
git push -u origin v3-compatibility
```

Создайте PR в свой форк для проверки. При необходимости предложите исправления upstream. Если новые файлы конфликтуют с обновлённым upstream — объедините изменения вручную, не слепо копируйте дерево.

## 4. CI и релиз

В форке GitHub Actions могут быть выключены. Включите их на вкладке Actions, проверьте CI: проверка публичного дерева, Python-тесты, Bash syntax, полный Go test/vet, Docker smoke test. Не игнорируйте красные тесты. Workflow использует major tags сторонних actions и теги базовых образов — для production после проверки закрепите SHA/digest.

Проверьте новый установщик/бэкап/обновление на отдельном сервере; полный цикл блокировка → сброс → повторная блокировка и отсутствие непредусмотренной реактивации пользователей. Не тестируйте изменение доступа на платящих клиентах.

После разрешения автора на распространение, зелёного CI и проверки кода, создайте тег на согласованном commit:

```bash
git tag -a v1.0.0-rc.1 -m "Remnawave 3.4.5 compatibility release candidate"
git push origin v1.0.0-rc.1
```

В Releases → Draft a new release выберите тег, вставьте текст из [RELEASE-NOTES.md](RELEASE-NOTES.md), отметьте Pre-release. Не добавляйте приватные архивы. Workflow GHCR **не публикует при push/tag автоматически**: запустите `Publish GHCR (manual, after rights clearance)` вручную для тега и подтвердите полученное разрешение. Если интерфейс не даёт выбрать тег, используйте GitHub CLI после `gh auth login`:

```bash
gh workflow run docker.yml --ref v1.0.0-rc.1 -f rights_confirmed=true
```

Проверьте permissions Packages в настройках форка. Multiarch собирается для AMD64/ARM64; это не подтверждает работу на ARM64. Workflow публикует только версионный тег, без `latest`. Не объявляйте готовый образ или бейдж зелёного CI до фактического завершения. Основной способ установки пока — локальная сборка проверенных исходников.

## 5. Чек-лист перед stable

- Получено и документировано разрешение upstream; сохранено авторство.
- Проверен git diff и история на секреты; приватные данные исключены.
- Полные Go-тесты/SQLite, CI и Docker сборки реально прошли.
- Проверены новые скрипты, резервирование/восстановление и откат на отдельном хосте.
- Проверен цикл на Remnawave 3.4.5: счётчик Basic, блокировка WhiteList, доступность нод, сброс, повторная блокировка, отключённые/просроченные пользователи.
- Версии и поддержанные режимы указаны честно; проверена архитектура, на которой публикуется гарантия поддержки.
