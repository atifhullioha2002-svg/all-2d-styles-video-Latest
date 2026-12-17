h=$(curl -s --max-time 20 -H "Accept-Language: en-US" "https://www.youtube.com/channel/$1")
s=$(echo "$h" | grep -oE '"content":"[^"]{0,20}subscribers"' | head -1 | sed -E 's/"content":"(.*) subscribers"/\1/')
printf '%s\t%s\n' "$1" "$s"
