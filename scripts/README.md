# 主页图片

`Profile assets` 在每天 00:00 UTC、手动触发和生成器变更时运行，仅从 main 发布。成功的 SVG 写入 `assets/`；单项失败保留上一次成功的文件并标记工作流失败。无需部署 Pages。默认分支需要允许 Actions 写入。

- `WAKATIME_API_KEY`：WakaTime 个人 OAuth token，需 `read_stats`，不是编辑器插件的 Key。累计、近 30 天和完整月份时长使用 `total_seconds`（不含 Other）；语言占比按返回的语言秒数归一。月份数据不可用时只展示摘要和语言，不补零。
- GitHub 默认使用 `github.token`。贡献和活跃天数取 GitHub 返回的贡献日历，可能含用户已公开的匿名私有贡献；周图是截至日历末日的连续 52 个七天区间。仓库数、Stars、语言默认仅统计个人拥有的非 Fork 公开仓库，语言按仓库代码字节计，不是个人编写量。
- 可选 `PROFILE_GH_TOKEN`：只在同意公开授权范围内的汇总后设置。使用个人账户的 fine-grained PAT，仅选择希望纳入的仓库，先用 Metadata 只读，不需要写权限。设置后聚合可见的个人非 Fork 仓库，组织仓库不在范围内。不会输出仓库名、项目名或原始响应。公开的汇总可能间接暴露技术栈和活动信息，移除 Secret 不会抹去历史提交。

本地测试：`python3 -B -m unittest discover -s scripts`。在仓库根目录设好对应环境变量后，运行 `python3 scripts/render_profile.py github`（另需 `GITHUB_REPOSITORY_OWNER` 和 `GH_TOKEN`）或 `python3 scripts/render_profile.py waka`。不要提交凭据。
