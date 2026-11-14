# 维护与新增技能

1. 在 `skills/<name>/` 放置完整技能包，入口为 `SKILL.md`，目录名与 frontmatter 的 name 相同。必要脚本、资料与模板跟随技能保存。
2. 仅使用开放规范允许的顶层字段；其他元数据放在 metadata 中，值为字符串。核心任务不依赖某个 AI 宿主；实际 CLI、服务和操作系统依赖应写清楚。
3. 在 skills.json 登记名称、路径、分类、摘要、description、requires、portability 与来源许可；更新 SKILLS.md 和 README 数量。
4. 同名版本先比较完整目录。用户要求本地优先时以本地选定版本替换；远端独有技能保留。避免新增同名入口、运行缓存、个人数据、Cookie 或令牌。
5. 保留许可证与署名；记录改编，不把一个包的许可证扩展到全仓库。无许可说明时如实标注，不能自行认定第三方允许任意再分发。
6. 安装 requirements-validation.txt 后运行 `python -X utf8 tools/validate_library.py`。生成器在文档变更后运行并执行 --check。脚本行为变更另做对应输入输出验证；格式通过不代替真实业务验收。

同一个技能的跨 AI 测试请记录宿主、工具条件、输入、产物和未验证部分。保留的适配说明不是全库的强制运行环境。

修改技能包后，审阅差异，再运行 `python -X utf8 tools/validate_library.py --write-lock` 更新完整性哈希并验证；默认不带此选项时只检查。哈希对不含 NUL 字节的文件统一 CRLF 为 LF，避免 Windows/Linux 换行差异造成误报。
