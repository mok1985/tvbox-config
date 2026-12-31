# 夸克盘搜接口 · GitHub Actions 自动维护版

把这套文件放进 GitHub 仓库后，GitHub 会每天（北京时间 04:17）自动运行
`update_quark_lite.py`：从饭太硬拉最新配置 → 解出图片里的 JSON → 只保留你的
10 个站点 → 自动更新 `fty-quark-lite.json` / `fty-quark-lite.txt`。
以后不用再碰 U 盘，也不用再手动导入。

**它会自己找路：** 每次运行都会先打开饭太硬的导航页，读出它当前公布的
「饭太硬 / 备用」入口，再逐个试着拉配置。所以饭太硬换了域名、换了主地址，
也不用你再去到处找——脚本会跟过去；导航页打不开时还会用兜底地址、第三方聚合页和镜像配置。

## 一次性设置（大约 10 分钟）

1. **注册 GitHub（免费）**：打开 <https://github.com/signup>，用邮箱注册并验证。
2. **新建仓库**：右上角 `+` → New repository → Repository name 填 `tvbox-config`
   → 选 **Public** → Create repository（不要勾 Add a README）。
3. **上传本文件夹里的所有内容**：仓库页面 → Add file → Upload files
   → 把 `github-auto` 里的内容全部拖进去 → Commit changes。
   > 重点：一定要带上 `.github/workflows/update.yml` 这个文件。
   > 上传完仓库里应该能看到 `.github/workflows/update.yml`、`update_quark_lite.py`、
   > `fty-quark-lite.json`、`fty-quark-lite.txt`、`README.md`。
4. **打开写入权限**：仓库 Settings → Actions → General →
   Workflow permissions → 选 **Read and write permissions** → Save。
5. **跑第一次**：仓库 Actions 标签 → 左边点「自动更新夸克接口」
   → 右边 Run workflow → Run workflow。等十几秒变成绿色勾就成功了。

## 影视仓里填的地址

把 `你的用户名`、`你的仓库名` 换成自己的：

- 首选（国内一般能通）：
  `https://cdn.jsdelivr.net/gh/你的用户名/你的仓库名@main/fty-quark-lite.txt`
- 备用：
  `https://gh-proxy.com/https://raw.githubusercontent.com/你的用户名/你的仓库名/main/fty-quark-lite.txt`

影视仓 → 设置 → 配置地址 → 粘贴上面其中一条 → 确定。
以后它每天自动更新，影视仓会按「缓存时长」自动拉新版本。

## 怎么确认在自动运行

- Actions 页面看最近一次运行是不是绿色勾；
- 点开 `fty-quark-lite.json` 看最近一次提交时间；
- 想立刻更新：Actions → 自动更新夸克接口 → Run workflow。

## 改保留站点 / 暂停

- 改站点：在 GitHub 网页里打开 `update_quark_lite.py`，点铅笔图标，改开头的
  `KEEP = [...]`，Commit changes 即可。
- 暂停：Actions → 自动更新夸克接口 → 右上 `...` → Disable workflow。

## 常见问题

- 刚跑完第一次时，jsDelivr 地址可能要等几分钟才有内容（CDN 缓存）。404 就等 5 分钟，
  或先用 gh-proxy 备用地址。
- 饭太硬又换域名了怎么办？不用管：下一次运行先看它的导航页，自动找到当前地址。
- Actions 跑红了：点进去看日志，把报错发我。通常是上游换了域名或格式。
- GitHub 公开仓库的 Actions 是免费的，不用绑卡。
- 定时任务可能晚几分钟到几十分钟，正常。
