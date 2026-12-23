# 数据密集型应用系统设计

**Designing Data-Intensive Applications**

中文译注 · Martin Kleppmann · O'Reilly Media, 2017 · 第一版（2017）

[书库首页](https://juanniaoxx.github.io/CS-Books-Chinese/) · [开始阅读](https://juanniaoxx-books.github.io/DDIA-Chinese/) · [完整目录](https://juanniaoxx-books.github.io/DDIA-Chinese/contents/) · [术语表](https://juanniaoxx-books.github.io/DDIA-Chinese/glossary/) · [GitHub 源码](https://github.com/juanniaoxx-books/DDIA-Chinese)

> 可靠性、可扩展性、可维护性三条主线，串起复制、分区、事务与流处理。

## 导读

DDIA 不教某个具体系统，而是提炼数据系统背后的「大想法」：可靠性、可扩展性、可维护性。全书沿数据模型与查询语言、存储与检索、编码与演化，进入复制、分区、事务、分布式系统的麻烦与一致性共识，最后讨论批处理、流处理与数据系统的未来。

它把数据库、消息队列、缓存、批处理框架放在同一张地图上比较，解释每种设计在什么条件下成立、代价是什么。读完之后，面对「选型」和「架构评审」会更有判断力。

**适合读者**：后端与数据工程师、架构师；准备系统设计面试的读者；想建立数据系统整体地图的人。

**阅读建议**

- 第 1–4 章是单机数据系统的基础：模型、存储、编码。
- 第 5–9 章是分布式核心：复制、分区、事务、故障与共识。
- 第 10–12 章进入批处理、流处理与未来方向；每章末尾的参考文献值得顺藤摸瓜。

## 内容概览

第 1–12 章正文全译（3 卷）。

| 卷 | 主题 | 范围 | 篇数 |
| --- | --- | --- | --- |
| 第 1 卷 | 数据系统基础 | 第 1–4 章 | 4 |
| 第 2 卷 | 分布式数据 | 第 5–9 章 | 5 |
| 第 3 卷 | 派生数据 | 第 10–12 章 | 3 |

<details>
<summary>展开完整章目（12 篇）</summary>

**第1卷　数据系统基础**

- 第 1 章　可靠、可扩展与可维护的应用系统
- 第 2 章　数据模型与查询语言
- 第 3 章　存储与检索
- 第 4 章　编码与演化

**第2卷　分布式数据**

- 第 5 章　复制
- 第 6 章　分区
- 第 7 章　事务
- 第 8 章　分布式系统的麻烦
- 第 9 章　一致性与共识

**第3卷　派生数据**

- 第 10 章　批处理
- 第 11 章　流处理
- 第 12 章　数据系统的未来

</details>

## 译本特色

- 三卷 12 章：数据系统基础、分布式数据、派生数据。
- 89 幅插图与大量案例，把抽象概念落到具体系统。
- 术语首次出现写作「中文（English）」，书末[术语表](https://juanniaoxx-books.github.io/DDIA-Chinese/glossary/)收录 199 条。
- 全文可检索，支持浅色/深色模式、字号调节与阅读进度；插图可点击放大；代码块可一键复制。

## 书库导航

同一书架上的全部书目：

| 分类 | 书目 |
| --- | --- |
| 系统与底层 | [操作系统：三个简单部分](https://juanniaoxx-books.github.io/OSTEP_Chinese/) · [UNIX 环境高级编程](https://juanniaoxx-books.github.io/APUN-Chinese/) · [Linux/UNIX 系统编程接口](https://juanniaoxx-books.github.io/Linux-UNIX-/) · [深入理解计算机系统](https://juanniaoxx-books.github.io/CSAPP-Chinese/) · [计算机程序的构造和解释](https://juanniaoxx-books.github.io/SICP-Chinese/) |
| C++ 语言与工程 | [C++ Primer 第 5 版](https://juanniaoxx-books.github.io/C-Primer_Chinese/) · [Effective C++ 双卷中文译注](https://juanniaoxx-books.github.io/Effective-morden-C-Chinese-Version/) · [C++ 模板：完整指南](https://juanniaoxx-books.github.io/Cpp_Templates-Chinese-Version/) · [C++ 并发编程实战](https://juanniaoxx-books.github.io/C-Concurrency-in-Action-Chinese-Version/) · [STL源码剖析](https://juanniaoxx-books.github.io/STL-/) |
| 数据、网络与算法 | [数据库系统概念](https://juanniaoxx-books.github.io/CMU15445_Book/) · **数据密集型应用系统设计** · [算法导论](https://juanniaoxx-books.github.io/CLRS-Chinese/) · [深入浅出 SQL](https://juanniaoxx-books.github.io/Head-First-SQL-Chinese/) · [计算机网络：自顶向下方法](https://juanniaoxx-books.github.io/ComputerNetwork_Top_to_Down_Chinese/) · [破解编程面试：189 道编程题与解答](https://juanniaoxx-books.github.io/CTCI-Chinese-Version/) |
| 数学基础 | [具体数学](https://juanniaoxx-books.github.io/Concrete-Mathematics-Chinese/) |

## 版权说明

本书译文仅供学习交流。原书版权归 Martin Kleppmann 与 O'Reilly Media, 2017 所有，请勿用于商业用途。
