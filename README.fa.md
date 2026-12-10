<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo-light.svg" width="540" alt="Papilio Graph">
  </picture>
  <h1>Papilio Graph</h1>
  <p>ابزارهای تایپ‌دار دیتابیس گراف برای برنامه‌های ماژولار پایتون</p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml"><img alt="وضعیت CI" src="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml/badge.svg"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="نسخه در PyPI" src="https://img.shields.io/pypi/v/papilio-graph?logo=pypi&amp;logoColor=white"></a>
    <a href="CONTRIBUTING.md"><img alt="پایتون ۳.۱۱ تا ۳.۱۴" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-007D85"></a>
  </p>
  <p><a href="docs/README.md">مستندات</a> · <a href="CONTRIBUTING.md">مشارکت</a> · <a href="README.md">English</a></p>
</div>

Papilio Graph یک کتابخانهٔ مستقل پایتون برای دیتابیس‌های گراف و الگوریتم‌های
گراف در حافظه است. به ابزارهای هوش مصنوعی یا فریم‌ورک وب وابسته نیست.

اولین یکپارچگی از مدل‌های بومی Neomodel روی Neo4j استفاده می‌کند.
[راهنمای شروع Neo4j](docs/neo4j.md) تعریف گره و رابطه و اجرای پیمایش فیلترشده
را نشان می‌دهد. برای تحلیل گراف بدون دیتابیس، از
[الگوریتم‌های Rust](docs/algo.md) استفاده کن.

## نصب

```sh
python -m pip install 'papilio-graph[neo4j]'
python -m pip install 'papilio-graph[algo]'
```

## مجوز

[MIT](LICENSE)
