# nesta
I wrote nesta because I kept squinting at minified API responses, and it grew into a JSON viewer that turns any document into a tree you can fold, search and copy from.

## The itch

You curl an endpoint and get four thousand characters on one line. You could pipe it through `jq`, which is great until you want to poke around: open this branch, peek at that array, work out the exact path to the field you need in code. A terminal is awkward for that. A browser extension needs a browser. A huge editor plugin needs a huge editor.

So nesta is a single Python file that opens a window with your JSON on the left and a tree on the right. That is all it is.

## Getting it running

```
python3 app.py
```

Or grab `nesta.pyz` from the Releases page and run `python3 nesta.pyz`.

It wants Python 3.8 or later and the tkinter module. If your Linux says `No module named tkinter`, install it with `sudo apt install python3-tk` (Debian and Ubuntu) or your distribution's equivalent. Windows and macOS builds from python.org ship with it.

## A tour of the window

**Left pane.** A plain text box. Paste JSON into it, or press Open to load a file. After loading a file, nesta parses it straight away. After pasting, press Parse pasted, or hit Ctrl+Enter.

**Right pane.** The tree. Objects show as `{3}` where the number is how many keys they hold, arrays show as `[10]`, and everything else shows its value. Click the little arrows to fold and unfold, or use Expand all and Collapse all at the top.

**Bottom bar.** When you select a node, you see its JSON path and its type. Two buttons there copy things to the clipboard.

## Paths

Select any node and the bar shows where it lives, in a notation close to JSONPath:

```
$.users[2].address["zip code"]
```

`$` is the document root. Dots lead into keys that look like plain identifiers. Square brackets hold array positions, counted from zero, and keys with spaces or odd characters appear in quotes. Copy path gives you that text exactly.

The notation is not a full query engine. nesta never evaluates paths for you; it only displays them. They are meant to be read by a human or pasted into your own code as a reminder of where a value sits.

## Searching

Type in the Search box and press Enter. nesta matches against object keys and against scalar values (strings, numbers, booleans, null). Matching ignores case and looks for the text anywhere in the field.

- Every matching row is shaded pale yellow.
- Enter jumps to the next match, and Shift+Enter jumps to the previous one.
- F3 also steps forward, from anywhere in the window.
- The tree opens the parent branches for you so the hit is visible.
- Changing the search text starts over from the first match.

Container nodes only match by key. Searching `3` will not match an array just because it holds three items, since that count is display text rather than data.

## Copying

Copy value puts the selected node on the clipboard. Strings go as plain text without quote marks, which is usually what you want when copying an URL or an error message. Numbers, objects and arrays go as formatted JSON with two-space indentation.

## Pretty-print and minify

Both buttons act on the text in the left pane. They parse first, so they double as a validity check, then rewrite the text:

- **Pretty-print** indents with two spaces.
- **Minify** strips all optional whitespace.

Non-ASCII characters stay as they are rather than turning into `\u` escapes. If your text is not valid JSON, you get the parser's message, including the line and column, in the status area, and your text stays untouched.

## Keys

| Keys | What happens |
| --- | --- |
| Ctrl+O | Open a file |
| Ctrl+Enter | Parse the pasted text |
| Ctrl+F | Move to the Search box |
| Enter, then Shift+Enter | Next and previous match, with focus in Search |
| F3 | Next match |

## Settings

There is almost nothing to remember: the folder you last opened a file from, so the next Open dialog starts there. It lives in `state.json` inside `~/.config/nesta/` on Linux and macOS, or `%APPDATA%\nesta` on Windows. Delete the file to reset it. Your JSON content is never stored.

## Honest limitations

- The whole document is turned into tree rows at once, so a file of several hundred megabytes will make the window sluggish, and may exhaust memory.
- Duplicate keys inside one object collapse to the last value, because Python's JSON parser works that way.
- Large integers and long decimals survive parsing, but floats may print differently from how they were written, such as `1.0` staying `1.0` but `1e2` becoming `100.0`.
- It is a viewer. You cannot edit a value in the tree and save it back.
- JSON with comments, trailing commas or single-quoted strings is rejected, since that is not JSON.
- Only UTF-8 files open reliably.

## Questions I get

**Does it send my data anywhere?** No. It never opens a network connection.

**Can it open NDJSON, one object per line?** Not yet. Paste a single line at a time, or wrap the records in an array first.

**Why does the root say `$`?** Because every path starts there.

## Maybe later

- Editing values in place
- Lazy loading for enormous files
- Remembering the last-opened folder
- Optional JSONPath queries

## Licence

MIT; see the separate licence file.
