"""Regenerate the GitHub guides and the embedded offline index. Python 3.9+."""
from pathlib import Path
import collections
import json
import re
import sys

BASE = Path(__file__).resolve().parent
db = json.loads((BASE / 'skills.json').read_text(encoding='utf-8'))
date = db['snapshot']
cats, sectors, rows = (db[k] for k in ('categories', 'industries', 'skills'))
by_id = {s['id']: s for s in rows}
count = collections.Counter(s['source'] for s in rows)
volta = 'https://github.com/VoltAgent/claude-code-skills/blob/' + db['voltagent_revision'] + '/README.md'
sources = ['Anthropic', 'OpenAI', 'VoltAgent']
check = '--check' in sys.argv

def validate():
    for group in (cats, sectors, rows):
        assert len({item['id'] for item in group}) == len(group)
        assert all(isinstance(item['id'], int) and item['id'] > 0 for item in group)
    assert len({(s['repo'].lower(), s['path']) for s in rows}) == len(rows)
    for s in rows:
        owner = s['repo']
        assert re.fullmatch(r'[\w.-]+/[\w.-]+', owner)
        assert re.fullmatch(r'[a-f0-9]{40}', s['revision'])
        assert re.fullmatch(r'(?:[\w.-]+/)*SKILL\.md', s['path'])
        assert '..' not in s['path'].split('/')
        assert s['url'] == 'https://github.com/{repo}/blob/{revision}/{path}'.format(**s)
        assert s['source'] in sources and s['summary'].strip() and s['name'].strip()
        assert s['category'] in {c['id'] for c in cats}
        assert s['industries'] and set(s['industries']) <= {b['id'] for b in sectors}
        assert s['source'] != 'VoltAgent' or s['index_line'] > 0
    for c in cats:
        assert all(by_id[i]['category'] == c['id'] for i in c['examples'])
    for b in sectors:
        assert all(b['id'] in by_id[i]['industries'] for i in b['examples'])

def save(file, text):
    path = BASE / file
    if check:
        if path.read_text(encoding='utf-8') != text:
            raise SystemExit('请重新构建 ' + file)
    else:
        path.write_text(text, encoding='utf-8')

def label(s):
    return s['name'] + (' · 系统' if '/.system/' in s['path'] else '')

def link(i):
    s = by_id[i]
    return f"[{label(s)}]({s['url']})"

def examples(item):
    return ' · '.join(map(link, item['examples']))

def origin(s):
    owner = s['repo'].split('/')[0]
    return f"[{owner}](https://github.com/{s['repo']})"

def snapshot(name):
    s = next(s for s in rows if s['source'] == name)
    return f"https://github.com/{s['repo']}/tree/{s['revision']}/skills"

def readme():
    a = [f"""# Agent Skills 中文清单

**{len(rows)} 个技能条目**　·　**{len(cats)} 个任务大类**　·　**{len(sectors)} 个行业与业务场景**　·　{date}

按想完成的工作找技能。每条都附中文说明，点击名称可直接阅读对应版本的 `SKILL.md`。

[按行业找](INDUSTRIES.md)　/　[浏览完整清单](CATALOG.md)　/　[下载离线搜索页](https://github.com/zhangcheng0688/agent-skills-zh/raw/refs/heads/main/search.html)　/　[获取 JSON](skills.json)

## 从一件具体的事开始

| 我想做什么 | 可以先看这些技能 |
| --- | --- |
| 把 Excel 销售表做成汇报 PPT | {link(4)} 处理数据 → {link(191)} 检查图表 → {link(3)} 制作幻灯片 |
| 把访谈剪成有字幕的竖屏视频 | {link(35)} 转写 → {link(146)} 定位原话 → {link(147)} 剪辑 |
| 为小红书准备一篇新品笔记 | {link(79)} 选题 → {link(81)} 写稿 → {link(136)} 发布前校对 |
| 把客户反馈变成产品需求 | {link(128)} 整理访谈 → {link(127)} 排序 → {link(106)} 写 PRD |
| 做一个可以演示的网页 | {link(14)} 实现页面 → {link(16)} 测试 → {link(66)} 部署预览 |
| 把每周例行工作写成技能 | {link(19)} 编写说明 → {link(169)} 测试用例 → {link(180)} 评估效果 |

## 按任务选大类

每条技能只计入一个主类。点击类名可查看该类的全部条目和示例提问。

| 大类 | 条目 | 适用任务 |
| --- | ---: | --- |"""]
    for c in cats:
        n = sum(s['category'] == c['id'] for s in rows)
        a.append(f"| [{c['name']}](CATALOG.md#{c['name']}) | {n} | {c['description']} |")
    a.extend(['', '## 按行业找案例', ''])
    for k in range(0, len(sectors), 3):
        a.extend(['　·　'.join(f"[{b['name']}](INDUSTRIES.md#{b['name']})" for b in sectors[k:k+3]), ''])
    a.append(f"""[行业指南](INDUSTRIES.md)列出常见岗位、工作步骤和技能组合，另附金融、医疗、法律、制造等专业方向的上游入口。

## 怎么用

1. **先查说明。** 在清单中点技能名查看固定版本，点作者名进入项目主页查看最新安装方法。离线检索只需把 [search.html](search.html) 下载到本地，用浏览器打开。可组合筛选行业、大类和来源。
2. **核对要求。** 阅读技能目录中的脚本、依赖、权限和许可证。部分功能需要插件、账号、付费 API 或特定客户端。清单核对了文件路径，未逐项安装、运行或审计。
3. **按工具安装。** 参考 [Claude Code 技能指南](https://code.claude.com/docs/en/skills) 或 [Codex 技能指南](https://developers.openai.com/codex/skills/)。安装时以完整技能目录为单位，保留配套脚本和资源。涉及上传、发布、部署时，先用样例数据预览并确认目标。
4. **给出明确任务。** 例如，安装对应技能后可说「用 pptx 把这份调研报告整理成六页客户汇报。每页保留一个结论，并在备注中注明来源页码。」

## 来源与收录范围

| 来源快照 | 条目 | 收录方式 |
| --- | ---: | --- |
| [Anthropic / skills]({snapshot('Anthropic')}) | {count['Anthropic']} | 收录 skills 目录下的技能，排除仓库外层模板 |
| [OpenAI / skills]({snapshot('OpenAI')}) | {count['OpenAI']} | 收录 .curated 与 .system 下的历史示例，系统条目加注标识 |
| [VoltAgent / claude-code-skills]({volta}) | {count['VoltAgent']} | 从团队和社区项目中精选，定位到实际技能文件，保留原作者链接 |

> [!NOTE]
> [OpenAI 已将原仓库标记为弃用](https://github.com/openai/skills#readme)。新项目可优先查阅 [OpenAI Plugins](https://github.com/openai/plugins)。这里保留旧版示例供检索和比较。

按「仓库 + 文件路径」去重，覆盖 {len(set(s['repo'] for s in rows))} 个技能仓库。同名技能可能有不同作者或不同实现，例如两种 PDF 工作流和 OpenAI 的两份 openai-docs。行业标签由本清单根据应用场景整理，允许交叉。

## 维护与署名

[skills.json](skills.json) 保存中文说明、分类、行业、来源和版本。社区条目的 `index_line` 对应 [VoltAgent 索引快照]({volta}) 中的行号。编辑数据后运行 `python3 build.py` 重建首页、行业指南、技能清单和离线索引，运行 `python3 build.py --check` 检查一致性。脚本不自动抓取新版本。

感谢各项目维护者。清单只提供说明和链接，不包含上游技能程序。VoltAgent 的索引采用 [MIT 许可](VoltAgent-LICENSE.txt)，各技能遵循原项目的许可条款。""")
    return '\n'.join(a)+'\n'

def catalog():
    a = ['# 按任务查技能', '', f'[返回首页](README.md)　·　[按行业查找](INDUSTRIES.md)　·　{len(rows)} 条　·　{date}', '',
         '名称链接到对应版本的技能说明，作者链接到项目主页。OpenAI 条目为已弃用仓库中的历史示例。', '',
         ' · '.join(f"[{c['name']}](#{c['name']})" for c in cats)]
    for c in cats:
        items = [s for s in rows if s['category'] == c['id']]
        a.extend(['', '## '+c['name'], '', f"**{len(items)} 条**　{c['description']}", '',
                  '> 试着这样问　'+c['prompt'], '', '| 技能 | 中文说明 | 作者 |', '| --- | --- | --- |'])
        for s in sorted(items,key=lambda s:(sources.index(s['source']),s['name'].lower())):
            a.append(f"| {link(s['id'])} | {s['summary']} | {origin(s)} |")
        a.extend(['', '[回到目录](#按任务查技能)'])
    return '\n'.join(a)+'\n'

def guide():
    a = ['# 行业与业务场景指南', '', '[返回首页](README.md)　·　[按任务查找](CATALOG.md)　·　[下载离线搜索页](https://github.com/zhangcheng0688/agent-skills-zh/raw/refs/heads/main/search.html)', '',
         '按行业查找，先看谁在什么业务中使用。按任务查找，先看需要完成哪一步。比如 transcribe 既能整理教师访谈，也能为短视频定位对白，主类都归入视频与音频。', '',
         '下表是按应用场景整理的选用建议。同一技能可用于多个行业，各行的条目数会有重叠。技能组合是可分步尝试的工作示例，各步骤之间可能需要手动传递文件。', '',
         '| 行业与场景 | 常见使用者 | 可筛选条目 | 典型用途 |', '| --- | --- | ---: | --- |']
    for b in sectors:
        n=sum(b['id'] in s['industries'] for s in rows)
        a.append(f"| [{b['name']}](#{b['name']}) | {b['people']} | {n} | {b['description']} |")
    a.extend(['', '[查看其他专业方向](#其他专业方向)'])
    for b in sectors:
        a.extend(['','## '+b['name'],'',b['example'],'','| 推荐技能 | 适合用在哪一步 |','| --- | --- |'])
        for j in b['examples']:
            a.append(f"| {link(j)} | {by_id[j]['summary']} |")
        a.extend(['','[回到行业总表](#行业与业务场景指南)'])
    a.extend(['','## 其他专业方向','',
              '以下链接指向 VoltAgent 原始目录中相应的条目，方便继续找专业工具。这些延伸入口未计入本清单，也未做逐项评估。涉及专业判断时请由相应领域人员复核。','',
              '| 领域 | 原始目录中的应用举例 |','| --- | --- |'])
    for title, areas in [
        ('金融与证券',[(1997,'行情数据整理'),(2019,'商业研究')]),
        ('医疗与健康',[(2005,'健康资料归纳与记录')]),
        ('法律与合规',[(2014,'法律工作流程索引'),(2066,'特定地区合规检查')]),
        ('工业制造与材料',[(2011,'机械工程研究'),(2018,'计算材料模拟'),(2090,'光学设计')]),
        ('电子与嵌入式',[(2024,'电路板设计复核'),(2079,'嵌入式工程与量产测试')]),
        ('建筑与城市交通',[(2078,'城市交通网络分析'),(2081,'建筑工程工具检索')]),
        ('智能家居',[(2009,'Home Assistant 自动化')]),
        ('新闻与资讯',[(2038,'按地区、关键词和日期查找新闻')])]:
        a.append('| '+title+' | '+' · '.join(f'[{label}]({volta}#L{n})' for n,label in areas)+' |')
    return '\n'.join(a)+'\n'

def offline():
    html = (BASE / 'search.html').read_text(encoding='utf-8')
    start = '<script type="application/json" id="catalog">'
    before, section = html.split(start)
    _, after = section.split('</script>', 1)
    data = json.dumps(db, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    return before+start+data+'</script>'+after

if __name__ == '__main__':
    validate()
    save('README.md', readme())
    save('CATALOG.md', catalog())
    save('INDUSTRIES.md', guide())
    save('search.html', offline())
    print(f'{len(rows)} 个条目 / {len(cats)} 个大类 / {len(sectors)} 个行业与业务场景')
