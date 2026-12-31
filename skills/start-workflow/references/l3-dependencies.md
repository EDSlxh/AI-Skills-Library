# L3 外部依赖与存证

技能库提供路由、配置探测器和依赖指纹。L3 的冻结、证据清单、治理审计和账本来自项目批准的独立部署。探测不下载、不执行外部工具，也不读取 Orca 状态。验证记录使用 Python 3.14 和 Node.js 22。

## 本地配置

在项目的 Git 忽略目录保存 `.local/start-workflow-l3.json`。如项目未忽略该目录，在工作区外保存配置，并将该文件的路径显式传给探测器。两个根目录可用绝对路径，或相对于配置文件所在目录的路径。

```json
{
  "schema_version": 1,
  "workflow_benchmarks_root": "<approved workflow-benchmarks root>",
  "context_ledger_root": "<approved context-ledger root>"
}
```

`schema_version` 须写为 JSON 整数 `1`。从获准的 workflow-benchmarks 仓完整导出 [固定依赖表](l3-dependencies.json)所列的 Git 提交，使用该导出目录作为根。可用 `git -C <approved-repository> archive --format=tar --output=<isolated-archive> <pinned-commit>` 重建，解包到独立目录。根中的治理脚本、动态导入、SSOT 清单、政策与交接文档均来自同一提交。context-ledger v2 使用获准部署，按表中的文件和 SHA-256 验证。比较前将 CRLF 归一为 LF。对新版本先验证整条治理链，再更新固定表。将 `<skill-root>` 替换为本技能入口所在目录，将配置改为实际路径：

```text
python "<skill-root>/scripts/probe_l3.py" --config "<local-config>"
```

退出 `0` 表示配置所指的 21 个文件匹配，下一步仍须确认解释器和项目权限。退出 `2` 表示配置、根目录、文件或指纹不合格。停止依赖该工具的 L3 存证，回填三栏纸条和 Orca Item 指针，记录缺项及责任人。L1/L2 流程可照常进行。

## 按领域执行

- **冻结与双轨审阅**。将 `$bench` 解析为 `workflow_benchmarks_root`。先运行下面的冻结命令。让独立裁判读取同根的 `templates/blueprint3-lite/evidence-checklist.md`，审阅前后都运行验证命令。每次验证都须退出 `0` 并显示 `MATCH`。按实际受控路径填写 `--include`，将输出放到不参与扫描的隔离目录。

  ```powershell
  $snapshotTool = Join-Path $bench 'templates/blueprint3-lite/snapshot-manifest.mjs'
  node $snapshotTool --root $projectRoot --include 'src,tests,docs' --out $snapshot
  node $snapshotTool --root $projectRoot --verify $snapshot
  ```

- **治理配置变更**。探测通过后，使用同一 `$bench` 下的治理 runner、gate 和原版 SSOT。项目批准其他清单时，需要重新建立并验证对应的固定契约。下面的 DB、Bot、技能、索引、运行账本与理由日志均由项目单独授权。先用隔离合成数据验证，再按项目授权接入真实输入。保留退出码和六段结构化检查；启用严格账本时提供至少一条有效记录。

  ```powershell
  $audit = Join-Path $bench 'scripts/audit_governance_drift.py'
  $gate = Join-Path $bench 'scripts/workflow_gate.py'
  $manifest = Join-Path $bench 'governance/ssot-manifest.json'
  python -B $audit --db $db --bots $bots --gate $gate --skills $skills --index $index --manifest $manifest --ledger $ledger --reasons-log $reasonsLog --no-report --json --strict-ledger
  ```

  独立复核可用固定版本的 `scripts/test_audit_governance_drift.py` 和账本 `v2/v2.test.mjs`。快照通过、文件匹配或帮助命令成功时，治理结果仍取实际 CLI 回执。
- **账本存证**。从 `context_ledger_root` 读取已固定的 `v2/README.md`，采用 `export-v2.mjs` 捕获或从冻结导出离线重建。独立裁判按 README 的头字段出具报告后，由已授权角色通过 `seal-acceptance.mjs` 封口，再重建导出并用 `ledger-v2.mjs verify <export-dir> <project-slug>` 验证。验收发布使用同一 README 的受保护阶段命令，写入限制在获批的独立导出目录。需要实际 Item 数据时仅用获准的 Orca 只读采集，离线验收和没有授权的场景使用批准的冻结输入。任一阶段缺失即保留待办，另行完成人工放行。
