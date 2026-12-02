-- Your corrections, applied last by rebuild.sh. One UPDATE per line.
-- UPDATE tools SET readme_para = 'text' WHERE name = 'dust';
UPDATE tools SET readme_examples = 'zellij -s work' || chr(10) || 'zellij attach -c work' || chr(10) || 'zellij ls' || chr(10) || 'zellij -l compact' || chr(10) || 'zellij kill-session work' || chr(10) || 'zellij kill-all-sessions' WHERE name = 'zellij';
UPDATE tools SET readme_examples = 'eza -la --git' || chr(10) || 'eza -T -L 2' || chr(10) || 'eza -l -s size -r' || chr(10) || 'eza -D' || chr(10) || 'eza -l --total-size' WHERE name = 'eza';
UPDATE tools SET readme_examples = 'tldr tar' || chr(10) || 'tldr -u' || chr(10) || 'tldr -p osx ls' || chr(10) || 'tldr git-rebase' WHERE name = 'tldr';
UPDATE tools SET readme_examples = 'jq . file.json' || chr(10) || 'jq ''.items[].name'' file.json' || chr(10) || 'jq -r ''.[] | .name'' file.json' || chr(10) || 'jq -c ''.[]'' file.json' || chr(10) || 'jq --arg n bob ''.[] | select(.name == $n)'' file.json' || chr(10) || 'jq -s . a.json b.json' WHERE name = 'jq';
UPDATE tools SET readme_examples = 'duf' || chr(10) || 'duf -only local' || chr(10) || 'duf /home' || chr(10) || 'duf -hide-mp ''/snap/*''' || chr(10) || 'duf -sort size' || chr(10) || 'duf -json' WHERE name = 'duf';
UPDATE tools SET readme_examples = 'tmux new -s work' || chr(10) || 'tmux ls' || chr(10) || 'tmux attach -t work' || chr(10) || 'tmux new -d -s job ''make all''' || chr(10) || 'tmux kill-session -t work' WHERE name = 'tmux';
