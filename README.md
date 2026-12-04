# CS 教材中文译注 · 开箱即用套件

> **本项目**：《数据密集型应用系统设计》（*Designing Data-Intensive Applications*，Martin Kleppmann，O'Reilly 2017）全书中文译注。
> 共 12 章、54 节、约 28.9 万字、89 幅插图；正文源文件为根目录 `c1.md`–`c12.md`。
> 本地预览：`.venv/bin/mkdocs serve`，浏览器打开 `http://127.0.0.1:8000/DDIA-Chinese/`。
> 译文由 AI 辅助生成，逐章经过统稿、`mkdocs build --strict` 与链接检查；仅供学习交流。

## 从章节源文件重建本站

章节正文在根目录 `c1.md`–`c12.md`，插图在 `images/`。`docs/chapters/`、`docs/images/`、`docs/contents.md`、`docs/glossary.md` 都是 `build_site.py` 生成的中间产物，已加入 `.gitignore`，不随仓库提交。

```bash
.venv/bin/python scripts/build_site.py      # 生成章节页、目录、术语表、导航
.venv/bin/mkdocs build --strict             # 构建 site/
.venv/bin/python scripts/check_links.py     # 检查站内链接与锚点
.venv/bin/mkdocs serve                      # 预览 http://127.0.0.1:8000/DDIA-Chinese/
```

把一本英文计算机教材（PDF）丢给 AI agent，逐章翻译成中文译注，并生成 MkDocs + Material 站点（可直接发布到 GitHub Pages）。

## 一、最快路径

1. **装依赖**（只需一次）：
   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```

2. **初始化项目**：把套件目录当工作区，原书 PDF 放在任意位置：
   ```bash
   python scripts/init_book.py --pdf "/path/book.pdf" \
       --title "数据库系统概念" --en-title "Database System Concepts" \
       --edition "第七版" --authors "Abraham Silberschatz 等" \
       --publisher "McGraw-Hill, 2020" --dest .
   ```
   生成 `book.yml`（章与卷）、`mkdocs.yml`、`docs/`、`images/`、`work/` 等。
   然后手工把 `book.yml` 里每章的 `zh: 第N章` 改成真正的中文标题（这是唯一必须手改的地方）。

3. **把 `TRANSLATION_WORKFLOW.md` 整段交给 AI agent**，并把里面的
   `{{PDF_PATH}}`、`{{SITE_DIR}}` 等占位符换成本项目的实际值。
   agent 会按「抽取 → 裁图 → 切分 → 并行翻译 → 统稿 → 构建 → 提交」逐章推进。

## 二、目录结构

```text
book.yml                 卷与章的注册表（唯一的项目配置）
mkdocs.yml               站点配置（nav 由脚本写入标记区间）
scripts/
  init_book.py           读 PDF 目录，生成 project 骨架
  extract_pdf.py         按章抽取英文正文（带页码标记）
  crop_figures.py        按图题自动裁切插图（PyMuPDF）
  split_chapter.py       按页把一章切成若干分片
  assemble_chapter.py    合并分片：脚注重编号、断句拼接、注号重排
  build_site.py          生成章节页/目录/术语表/导航/封面统计
  check_links.py         检查站内链接与锚点
templates/               首页、关于页、mkdocs、译文规范模板
theme/                   CSS、JS、字体、页头与 404 覆写
docs/                    站点源（首页、关于、assets、生成物）
images/chNN/             每章插图
data/glossary.tsv        全书术语表（en / zh / note / chapter）
work/                    抽取的原文、译文草稿、导读（不入库）
```

## 三、逐章操作（手工版）

```bash
# 1. 抽取一章（BOOK_PDF 也可用环境变量）
.venv/bin/python scripts/extract_pdf.py --pdf "$BOOK_PDF" --chapter 15

# 2. 裁图（生成 images/ch15/fig-15-N.png）
.venv/bin/python scripts/crop_figures.py --pdf "$BOOK_PDF" --chapter 15

# 3. 切分（页码见 PDF 书签）
.venv/bin/python scripts/split_chapter.py --chapter 15 \
  --spec "A:718-729:15.1 概述/15.2 代价,B:730-747:15.4 排序/15.5 连接,C:748-764:其余"

# 4. 派单翻译（见 TRANSLATION_WORKFLOW.md 的模板），草稿写到 work/drafts/ch15.partA.md 等

# 5. 写章首材料
#    work/ch15_abstract.md（本章导读）
#    work/ch15_intro.md（章首总述段）
#    work/ch15_terms.tsv（新增术语，en/zh/说明）

# 6. 统稿
.venv/bin/python scripts/assemble_chapter.py --chapter 15 --parts A,B,C

# 7. 构建
.venv/bin/python scripts/build_site.py
.venv/bin/mkdocs build --strict
.venv/bin/mkdocs serve        # 预览 http://127.0.0.1:8000/<site_url 路径>/
```

## 四、质量闸门

- `mkdocs build --strict` 必须零警告；
- `python scripts/check_links.py` 无缺失链接、无缺失锚点；
- 截图抽查：章节页顶部、一个代码块、一幅图、一处表格、页脚；
- 术语一致性：新词不得与 `data/glossary.tsv` 冲突；
- 每章单独 commit，便于回滚。

## 五、发布到 GitHub Pages

1. 新建仓库，把目录推送到 `main`；
2. 修改 `mkdocs.yml` 的 `site_url` 与 `extra.repo`；
3. 仓库 Settings → Pages → Source 选 **GitHub Actions**；
4. 推送后 `.github/workflows/deploy.yml` 自动构建发布。

## 六、说明

译文仅供学习交流，原书版权归原作者与出版方所有。请勿将整本译文用于商业用途。
