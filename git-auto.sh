#!/bin/bash

current_branch=$(git branch --show-current)

if [ -z "$1" ]; then
    echo "❌ Please provide a commit message"
    echo "Usage: ./git-auto.sh \"your message\""
    exit 1
fi

if [ -z "$2" ]; then
  echo "❌ Target branch required"
    echo "Usage: ./git-auto.sh \"message\" target-branch [remote]"
  exit 1
fi

target_branch="$2"
message="$1"

remote="${3:-origin}"

if ! git remote | grep -qx "$remote"; then
    echo "❌ Remote '$remote' does not exist"
    echo "Available remotes:"
    git remote | sed 's/^/  - /'
    exit 1
fi

echo "Current branch: $current_branch"
echo "Target branch: $target_branch"
echo "Remote: $remote"

if ! git show-ref --verify --quiet refs/heads/$target_branch; then
    echo "❌ Target branch '$target_branch' does not exist"
    exit 1
fi

git add .

if git diff --cached --quiet; then
    echo "⚠️ No changes to commit"
else
    git commit -m "$message"
fi

echo "⬇️ Pulling and pushing latest on $target_branch..."
git switch $target_branch || exit 1
git pull
git merge $current_branch

if [ $? -ne 0 ]; then
    echo "❌ Merge conflict! Resolve manually."
    exit 1
fi

git push $remote $target_branch

git switch $current_branch

echo "✅ Done"