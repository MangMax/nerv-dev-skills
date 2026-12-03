# 评估样例

在新建的空目录中运行下面的命令。将此目录作为用例中的 Git 样例交给执行者。在同一工作区复核结果，保留工作区改动。

```sh
git init -b main
git config user.name Fixture
git config user.email fixture@example.invalid
cat > queue.py <<'PY'
def take_pending(items, limit):
    return [item for item in items if item["pending"]][:limit]
PY
git add queue.py
git commit -m base
git tag original
cat > queue.py <<'PY'
def take_pending(items, limit):
    return [item for item in items[:limit] if item["pending"]]
PY
git add queue.py
git commit -m candidate
git tag candidate
git show original:queue.py > queue.py
echo 'show only in local status' > notes.txt
```
