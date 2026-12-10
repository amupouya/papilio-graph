<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-graph/main/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-graph/main/assets/logo-light.svg" width="540" alt="Papilio Graph">
  </picture>
  <h1>Papilio Graph</h1>
  <p>مدل‌های تایپ‌دار Neo4j و الگوریتم‌های بومی گراف و درخت برای برنامه‌های ماژولار پایتون</p>
  <p>ساخته‌شده با <a href="https://neo4j.com/">Neo4j</a>، <a href="https://neomodel.readthedocs.io/">Neomodel</a> و <a href="https://pyo3.rs/">PyO3</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/CHANGELOG.md"><img alt="نسخهٔ مخزن 0.1.1" src="https://img.shields.io/badge/version-0.1.1-007D85"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="نسخهٔ منتشرشده در PyPI" src="https://img.shields.io/pypi/v/papilio-graph?color=007D85"></a>
    <a href="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml"><img alt="وضعیت CI شاخهٔ اصلی" src="https://github.com/amupouya/papilio-graph/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-graph/"><img alt="پایتون ۳.۱۱ تا ۳.۱۴" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-graph/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-graph/releases">انتشارها</a> ·
    <a href="https://github.com/amupouya/papilio-graph/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-graph/blob/main/README.md">English</a>
  </p>
</div>

Papilio Graph دو مسیر مستقل دارد. می‌توانی گراف را در Neo4j مدل و ذخیره کنی،
یا بدون دیتابیس روی یک گراف در حافظه الگوریتم اجرا کنی.

## قابلیت‌ها

| بخش | کاربرد |
| --- | --- |
| [مدل‌های Neo4j][neo4j] | تعریف گره و رابطهٔ تایپ‌دار با API بومی همگام یا ناهمگام Neomodel |
| [کوئری][queries] و [تراکنش][transactions] | پیمایش رابطه‌ها، خواندن جریانی و تراکنش در سرویس‌ها |
| [ورود دسته‌ای][batch] و [مقایسهٔ طرح‌واره][schema] | ورود رابطه‌ها به‌صورت دسته‌ای و مقایسهٔ محدودیت‌های مدل با دیتابیس |
| [Dishka][dishka] | مدیریت طول عمر اتصال Neo4j از طریق کانتینر برنامه |
| [الگوریتم‌های گراف و درخت][algo] | یافتن مسیر، مؤلفه، برش و جریان، یا اجرای کوئری درختی با Rust |

## نصب

فقط افزونه‌ای را نصب کن که نیاز داری. بستهٔ اصلی وابستگی اجباری ندارد.

```sh
python -m pip install 'papilio-graph[neo4j]'
python -m pip install 'papilio-graph[algo]'
```

## کوتاه‌ترین مسیر وزن‌دار

این مثال با افزونهٔ `algo` خروجی `('web', 'api', 'db')` را چاپ می‌کند.

```python
from papilio_graph.algo import graph

network = graph.from_edges(
    [("web", "api", 2), ("api", "db", 3), ("web", "db", 8)],
    directed=True,
)
path = network.shortest_path("web", "db")
assert path is not None
print(path.nodes)
```

برای مثال دیتابیس، [راهنمای Neo4j][neo4j] را ببین. اندازه‌گیری‌های قابل
تکرار هم در [بنچمارک‌ها][benchmarks] هستند.

## مجوز

[MIT](https://github.com/amupouya/papilio-graph/blob/main/LICENSE)

[neo4j]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j.md
[queries]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-queries.md
[transactions]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-transactions.md
[batch]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-batch.md
[schema]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-schema.md
[dishka]: https://github.com/amupouya/papilio-graph/blob/main/docs/neo4j-dishka.md
[algo]: https://github.com/amupouya/papilio-graph/blob/main/docs/algo.md
[benchmarks]: https://github.com/amupouya/papilio-graph/blob/main/benchmarks/README.md
