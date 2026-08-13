# ontology-build

> A [Claude Code](https://docs.claude.com/en/docs/claude-code) skill that builds a domain ontology and emits a Protégé-compatible OWL file, following the **Noy & McGuinness "Ontology Development 101"** seven-step methodology — popularized in Chinese by [rogerspy's blog](https://rogerspy.github.io/2021/08/23/kg-build-ontology-method/).

本体图谱构建 skill — 基于rogerspy博客《知识图谱:知识建模(二)构建本体的方法论》,把七步法落地为可执行工作流,输出可直接导入 [Protégé](https://protege.stanford.edu/) 的 `.owl` 文件。

---

## Why

> 现实中并没有一个标准的、统一的本体构建方法。最好的方法就是根据实际业务需求去构建。本体构建是一个需要不断迭代的过程。

构建本体时最常踩的坑:一上来就写 OWL 标签,跳过了"先确定能力边界、枚举术语、思考类与属性的边界"这些前置环节,结果模型越写越乱。

本 skill 把这套方法论**固化为流程**:用户每说"帮我建一个 X 领域的本体",Claude 会按七步顺序引导(领域与能力问题 → 复用 → 术语枚举 → 类层级 → 属性 → 刻面 → 实例),每一步都和用户确认,最后产出通过校验的 `.owl` 文件。

## What you get

| 文件 | 作用 |
|---|---|
| `SKILL.md` | 七步工作流主文档 + 反模式表 |
| `templates/ontology-template.owl` | 带注释的 RDF/XML 骨架 |
| `scripts/validate_owl.py` | 交付前校验器:结构错误(XML 规范性、缺 Ontology、未声明 IRI、任意长度环)+ 建模规则告警(单子类父类、>12 子类、owl:Thing、缺 disjoint、命名规范)+ 可选 rdflib 语义解析 |
| `references/modeling-rules.md` | 文章 §4–§6 的建模规则检查清单 |
| `references/competency-questions.md` | Gruninger & Fox 风格的能力问题模板 |
| `references/owl-quick-reference.md` | OWL 常用公理 RDF/XML 代码片段 |
| `examples/BaijiuOntology.owl` | 白酒领域端到端示例(已校验,90 triples) |

## The seven steps

```
1. 确定领域与范围       →  列出 4–8 条 competency questions
2. 复用现有本体         →  OpenKG / Protege Ontology Library / DAML / schema.org …
3. 枚举重要术语         →  不分级别的名词/动词 brain-dump
4. 定义类与层级         →  top-down / bottom-up / middle-out(默认推荐)
5. 定义属性 (slots)     →  ObjectProperty / DatatypeProperty / AnnotationProperty
6. 定义刻面             →  domain / range / cardinality / 逆属性 / 枚举值
7. 构建实例             →  可选,看是否需要填充知识库
```

每个类与属性必须能追溯到至少一条 competency question,否则不进模型。

## Install

### As a Claude Code skill

```bash
git clone https://github.com/xwang152-jack/ontology-build.git \
  ~/.claude/skills/ontology-build
```

重启 Claude Code 后,skill 自动注册。下次你说:

- "帮我构建一个心血管疾病的知识图谱本体"
- "给我一个电商商品的 OWL schema,能导入 Protégé"
- "本体构建 / 知识图谱建模"

skill 会自动触发。

### Standalone use

不需要 Claude 也能直接用模板和校验器:

```bash
# 复制模板,把 DOMAIN 等占位符 token 替换为你的领域名(勿加尖括号)
cp templates/ontology-template.owl MyDomain.owl

# 校验
python3 scripts/validate_owl.py MyDomain.owl
# [OK] ontology looks well-formed and self-consistent.
```

校验器可选依赖 `rdflib`(未安装时跳过语义校验):

```bash
pip install rdflib   # 可选
```

## Worked example

`examples/BaijiuOntology.owl` 演示了完整流程,领域=白酒,能力问题:

- Q1. 白酒有哪些香型?
- Q2. 哪些白酒产自贵州?
- Q3. 茅台是酱香型吗?
- Q4. 哪些白酒酒精度 ≥ 53?

校验结果:

```bash
$ python3 scripts/validate_owl.py examples/BaijiuOntology.owl
[info] rdflib parsed OK: 90 triples
[OK] ontology looks well-formed and self-consistent.
```

在 Protégé 里 `File → Open` 选择该文件即可打开。

## Modeling rules (highlights)

完整清单见 [`references/modeling-rules.md`](references/modeling-rules.md)。几条硬规则:

- **`is-a` 必须传递**:`C ⊑ B` 且 `B ⊑ A` ⇒ `C ⊑ A`
- **同级兄弟类必须处于同一抽象层**:不要出现只有一个子类的父类;父类直接子类数保持在 2–12 之间
- **单复数二选一,全局一致**:不要 `wine ⊑ wines`
- **同义词不是不同的类**:用 `owl:equivalentClass` 或 `skos:altLabel`
- **互斥兄弟类要显式声明**:`owl:AllDisjointClasses`
- **Domain/Range 永远不要设成 `owl:Thing`**:取最通用又能覆盖的具体类
- **命名约定**:类名 `PascalCase`,属性 `camelCase`(建议 `has-X` / `-of` 后缀),IRI 尽量用 ASCII,CJK 放进 `rdfs:label`

## Methodology reference

- Noy, N.F. & McGuinness, D.L. *Ontology Development 101: A Guide to Creating Your First Ontology*. Stanford. <https://protege.stanford.edu/publications/ontology_development/ontology101.pdf>
- Uschold, M. & Gruninger, M. (1996). *Ontologies: Principles, Methods and Applications*.
- Gruninger, M. & Fox, M.S. (1995). *Methodology for the Design and Evaluation of Ontologies*.
- rogerspy. *知识图谱:知识建模(二)构建本体的方法论*. <https://rogerspy.github.io/2021/08/23/kg-build-ontology-method/>

## License

MIT. 见 [`SKILL.md`](SKILL.md) frontmatter。
