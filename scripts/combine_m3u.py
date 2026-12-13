
import os
import re
import json
import requests

OUTPUT = "live-events.m3u"

PLAYLISTS = json.loads(os.environ["PLAYLISTS_JSON"])

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*"
}


def fetch_playlist(url):
    """Read playlist content from websites or direct M3U links."""

    response = requests.get(
        url,
        headers=HEADERS,
        timeout=60,
        allow_redirects=True
    )

    response.raise_for_status()

    content = response.content.decode(
        "utf-8-sig",
        errors="replace"
    )

    return content.splitlines()


def update_group_title(extinf, group):
    """Replace or insert group-title."""

    group = group.replace('"', '\\"')

    if 'group-title="' in extinf:
        return re.sub(
            r'group-title="[^"]*"',
            lambda _: f'group-title="{group}"',
            extinf
        )

    return re.sub(
        r'(#EXTINF:[^ ]+)',
        lambda m: f'{m.group(1)} group-title="{group}"',
        extinf,
        count=1
    )


def process_playlist(lines, provider, out, seen):
    """Extract M3U entries and assign provider group title."""

    i = 0
    added = 0

    while i < len(lines):

        line = lines[i].strip()

        if not line.startswith("#EXTINF"):
            i += 1
            continue

        # Update group title using PLAYLISTS key
        extinf = update_group_title(line, provider)

        block = [extinf]
        stream = None

        i += 1

        while i < len(lines):
            current = lines[i].strip()

            if current.startswith("#EXTINF"):
                break

            if current:
                block.append(current)

                if current.startswith(("http://", "https://")):
                    stream = current
                    break

            i += 1

        if stream:
            if stream not in seen:
                seen.add(stream)

                out.write("\n".join(block))
                out.write("\n\n")

                added += 1

        i += 1

    return added


def main():

    seen = set()
    total = 0
    failed = 0

    with open(OUTPUT, "w", encoding="utf-8") as out:

        out.write("#EXTM3U\n\n")

        for provider, url in PLAYLISTS.items():

            print(f"\nFetching {provider}...")

            try:
                lines = fetch_playlist(url)

                count = process_playlist(
                    lines,
                    provider,
                    out,
                    seen
                )

                total += count

                print(f"{provider}: {count} channels added")

            except Exception as e:
                failed += 1
                print(f"{provider}: Failed - {e}")

    print("\n========== SUMMARY ==========")
    print(f"Total unique channels: {total}")
    print(f"Failed providers: {failed}")
    print(f"Output: {OUTPUT}")
    print("=============================")


if __name__ == "__main__":
    main()
