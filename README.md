# web-traffic-generator

Generates web traffic for security monitoring tests, such as checking what an
IDS, IPS or firewall logs. It picks a site from your list, follows random links,
waits a few seconds between pages, then starts again.

It downloads page HTML only, not images, stylesheets or scripts, and does not
run JavaScript. These are real requests to real sites: only test from networks
where you are allowed to.

## Run it

You need Python 3. There is nothing to install.

```bash
./gen.py                  # visit the sites in config.json
./gen.py example.com      # visit only the site you name (links may lead elsewhere)
./gen.py --quiet          # no line per page
```

Press Ctrl+C to stop.

## Reading the output

```
Visiting 7 sites. Press Ctrl+C to stop.
[1] 200  77.6 KB  https://www.reddit.com  next in 7s
[2] 404  1.2 KB  https://example.com/gone  next in 5s
[3] ERR  timed out  https://example.org  next in 9s
^C
Stopped: 3 pages (2 failed), 78.8 KB
```

Each line shows the page number, the server's response (or `ERR` and the
reason), the page size, the address and the wait before the next request. A blank
line means it is starting again from one of your sites.

## Settings

Edit `config.json`.

| Setting | Meaning |
| --- | --- |
| `ROOT_URLS` | Sites to start from |
| `MIN_DEPTH`, `MAX_DEPTH` | How many links to follow from a starting site |
| `MIN_WAIT`, `MAX_WAIT` | Seconds to wait between requests (at least 1) |
| `BLACKLIST` | Links containing any of these strings are not followed |
| `USER_AGENT` | Browser identity sent to websites |

A `429` (too many requests) response adds 10 seconds to the wait, until a page
loads successfully again.

## Credits

Written by [Eric Capuano](https://github.com/ecapuano/web-traffic-generator),
with changes by shyft, rarawls and others. MIT license, see [LICENSE](LICENSE).
