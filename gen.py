#!/usr/bin/env python3

#
# written by @eric_capuano
# https://github.com/ecapuano/web-traffic-generator
#
# published under MIT license :) do what you want.
#

# 20170714 shyft ADDED python 2.7 and 3.x compatibility and generic config
# 20200225 rarawls ADDED recursive, depth-first browsing, color stdout
import argparse
import gzip
import json
import os
import random
import sys
import time
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import quote, urldefrag, urljoin
from urllib.request import HTTPCookieProcessor, Request, build_opener
# Settings live in config.json, next to this script
CONFIG_FILE = os.path.join(os.path.dirname(os.path.realpath(__file__)),
                           'config.json')
config = {}


def load_config():
    """ Read config.json, or exit with a message saying what is wrong """
    try:
        with open(CONFIG_FILE, encoding='utf-8') as file:
            settings = json.load(file)
        for name in ('DEPTH', 'WAIT'):
            if settings['MIN_' + name] > settings['MAX_' + name]:
                raise ValueError('MIN_{0} is larger than MAX_{0}'.format(name))
        if settings['MIN_DEPTH'] < 0 or settings['MIN_WAIT'] < 1:
            raise ValueError('MIN_DEPTH must be 0 or more, MIN_WAIT 1 or more')
        if not settings['ROOT_URLS']:
            raise ValueError('ROOT_URLS is empty')
        for name in ('BLACKLIST', 'USER_AGENT'):
            settings[name]  # fail now if a setting is missing
    except KeyError as error:
        sys.exit('{}: missing setting {}'.format(CONFIG_FILE, error))
    except (OSError, ValueError, TypeError) as error:
        sys.exit('{}: {}'.format(CONFIG_FILE, error))
    config.update(settings)


def readable_size(size):
    """ 77600 -> '77.6 KB' """
    if size < 1000:
        return '{} B'.format(size)
    for unit in ('KB', 'MB', 'GB'):
        size /= 1000
        if size < 1000:
            return '{:.1f} {}'.format(size, unit)
    return '{:.1f} TB'.format(size / 1000)


# Totals for the summary shown on exit
pages = 0
failed = 0
total_bytes = 0

# Set by --quiet
quiet = False


def count(number, word):
    """ count(1, 'page') -> '1 page', count(2, 'page') -> '2 pages' """
    return '{} {}{}'.format(number, word, '' if number == 1 else 's')


def say(message):
    """ Print progress, unless --quiet was given """
    if not quiet:
        print(message, flush=True)


# Added to the normal wait while a server says we are too fast (HTTP 429)
extra_wait = 0


# Pages that failed or had no links; they are not followed again
dead_ends = set()


def fetch(url):
    """ Download a page. Returns (status, final URL, body as bytes) """
    # Encode spaces and non-English characters, leaving the rest as it is
    address = quote(url, safe="!#$%&'()*+,/:;=?@[]~")
    request = Request(address, headers={'User-Agent': config['USER_AGENT'],
                                        'Accept-Encoding': 'gzip'})
    # Some sites loop on redirects unless cookies are kept
    opener = build_opener(HTTPCookieProcessor(CookieJar()))
    try:
        response = opener.open(request, timeout=5)
    except HTTPError as error:  # the server answered with 4xx or 5xx
        response = error

    with response:
        body = response.read()
        if response.headers.get('Content-Encoding') == 'gzip':
            body = gzip.decompress(body)
        return response.getcode(), response.geturl(), body


def do_request(url):
    """ Load a page. Returns (result text, page), page being None on failure """
    global pages, failed, total_bytes, extra_wait

    pages += 1
    try:
        status, final_url, body = fetch(url)
    except Exception as error:  # DNS, refused, timeout, bad address...
        failed += 1
        return 'ERR  {}'.format(getattr(error, 'reason', error)), None

    total_bytes += len(body)
    result = '{}  {}'.format(status, readable_size(len(body)))

    if status == 200:
        extra_wait = 0
        return result, (final_url, body.decode('utf-8', errors='replace'))

    failed += 1
    if status == 429:  # too many requests
        extra_wait += 10
        result += '  (too fast, slowing down)'
    return result, None


class LinkParser(HTMLParser):
    """ Collects the href of every <a> tag """

    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get('href')
        if tag == 'a' and href:
            self.hrefs.append(href)


def get_links(base_url, html):
    """ Return the web links on a page that we are allowed to follow """
    parser = LinkParser()
    parser.feed(html)

    links = []
    for href in parser.hrefs:
        try:
            link = urldefrag(urljoin(base_url, href.strip())).url
        except ValueError:  # malformed address
            continue
        if (link.startswith(('http://', 'https://'))
                and link not in dead_ends
                and not any(b in link for b in config['BLACKLIST'])):
            links.append(link)
    return links


def browse(url, depth):
    """ Load a page, then follow up to `depth` random links from it """
    for remaining in range(depth, -1, -1):
        result, page = do_request(url)

        wait = random.randint(config['MIN_WAIT'], config['MAX_WAIT'])
        wait += extra_wait
        say('[{}] {}  {}  next in {}s'.format(pages, result, url, wait))
        time.sleep(wait)

        links = get_links(*page) if page and remaining else []
        if not links:
            if remaining:  # stopped early: a dead end
                dead_ends.add(url)
            return

        url = random.choice(links)


def main():
    global quiet

    parser = argparse.ArgumentParser(
        description='Browse websites at random to generate web traffic. '
                    'Settings are in config.json.')
    parser.add_argument('-q', '--quiet', action='store_true',
                        help='do not print a line for each page')
    parser.add_argument('urls', nargs='*', metavar='URL',
                        help='sites to visit instead of those in config.json')
    args = parser.parse_args()
    quiet = args.quiet

    load_config()
    sites = [url if '://' in url else 'https://' + url
             for url in args.urls] or config['ROOT_URLS']
    print('Visiting {}. Press Ctrl+C to stop.'.format(count(len(sites), 'site')),
          flush=True)

    try:
        while True:
            depth = random.randint(config['MIN_DEPTH'], config['MAX_DEPTH'])
            browse(random.choice(sites), depth)
            say('')
    except KeyboardInterrupt:
        print('\nStopped: {} ({} failed), {}'.format(
            count(pages, 'page'), failed, readable_size(total_bytes)))


if __name__ == "__main__":
    main()
