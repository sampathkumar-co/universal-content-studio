"""Read account analytics using explicitly supplied, authorized tokens."""
import argparse
import datetime as dt
import getpass
import json
import re
import sqlite3
from contextlib import closing
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get_json(endpoint, params, token):
    if endpoint != 'https://youtubeanalytics.googleapis.com/v2/reports' and not re.fullmatch(
        r'https://graph[.]instagram[.]com/v[0-9]{1,3}[.]0/[0-9]{1,30}/insights', endpoint
    ):
        raise ValueError('Unrecognized analytics endpoint')
    request = Request(endpoint + '?' + urlencode(params),
                      headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
    try:
        with build_opener(NoRedirects()).open(request, timeout=30) as response:
            payload = response.read(5_000_001)
    except HTTPError as error:
        raise RuntimeError(f'Analytics request rejected (HTTP {error.code})') from None
    except URLError:
        raise RuntimeError('Could not reach analytics provider') from None
    if len(payload) > 5_000_000:
        raise ValueError('Analytics response exceeds size limit')
    return json.loads(payload)


def youtube(video_id, start, end, token, retention=False):
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        raise ValueError('Invalid YouTube video ID')
    if dt.date.fromisoformat(start) > dt.date.fromisoformat(end):
        raise ValueError('Start date follows end date')
    metrics = ('audienceWatchRatio,relativeRetentionPerformance' if retention else
               'views,averageViewDuration,averageViewPercentage,shares,subscribersGained,subscribersLost')
    params = dict(ids='channel==MINE', startDate=start, endDate=end,
                  filters='video==' + video_id, metrics=metrics)
    if retention:
        params['dimensions'] = 'elapsedVideoTimeRatio'
    response = get_json('https://youtubeanalytics.googleapis.com/v2/reports', params, token)
    columns = [column['name'] for column in response['columnHeaders']]
    rows = [dict(zip(columns, row, strict=True)) for row in response.get('rows', [])]
    return dict(platform='youtube', post_id=video_id, kind='retention' if retention else 'summary',
                query=params, measurements=rows)


def instagram(media_id, version, token, metrics):
    if not re.fullmatch(r'[0-9]{1,30}', media_id) or not re.fullmatch(r'v[0-9]{1,3}[.]0', version):
        raise ValueError('Expected numeric media ID and Graph API version such as vNN.0')
    names = metrics.split(',')
    if not all(re.fullmatch(r'[a-z][a-z0-9_]{0,60}', name) for name in names):
        raise ValueError('Invalid metric name')
    params = {'metric': metrics}
    response = get_json(f'https://graph.instagram.com/{version}/{media_id}/insights', params, token)
    # Keep metric windows and native fields, omit paging URLs and request metadata.
    return dict(platform='instagram', post_id=media_id, kind='media_insights',
                query={'version': version, **params},
                measurements=[{k: item[k] for k in ('name', 'period', 'values', 'total_value')
                               if k in item} for item in response['data']])


SCHEMA = """CREATE TABLE IF NOT EXISTS provider_reports(
    platform TEXT, post_id TEXT, kind TEXT, observed_at TEXT, payload TEXT,
    PRIMARY KEY(platform, post_id, kind, observed_at))"""


def store(db, result):
    observed = dt.datetime.now(dt.timezone.utc).isoformat()
    result = {**result, 'observed_at': observed}
    with closing(sqlite3.connect(db)) as connection, connection:
        connection.execute(SCHEMA)
        connection.execute('INSERT INTO provider_reports VALUES (?, ?, ?, ?, ?)',
                           (result['platform'], result['post_id'], result['kind'],
                            observed, json.dumps(result, allow_nan=False)))
    return result


def history(db, platform, post_id):
    # Open an existing database in read-only mode.
    from pathlib import Path
    with closing(sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True)) as connection:
        if not connection.execute(
                "SELECT 1 FROM sqlite_master WHERE name='provider_reports'").fetchone():
            return []
        return [json.loads(row[0]) for row in connection.execute(
            'SELECT payload FROM provider_reports WHERE platform=? AND post_id=? ORDER BY observed_at',
            (platform, post_id))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    for name in ('youtube', 'instagram', 'history'):
        sub = subs.add_parser(name)
        sub.add_argument('db')
        sub.add_argument('post_id')
        if name == 'youtube':
            sub.add_argument('start')
            sub.add_argument('end')
            sub.add_argument('--retention', action='store_true')
        elif name == 'instagram':
            sub.add_argument('--version', required=True)
            sub.add_argument('--metrics', default='views,reach,saved,shares')
        else:
            sub.add_argument('platform', choices=['youtube', 'instagram'])
    args = parser.parse_args()
    if args.command == 'history':
        result = history(args.db, args.platform, args.post_id)
    else:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            token = getpass.getpass('Authorized read-only access token: ').strip()
        if not token:
            parser.error('Access token is required')
        if args.command == 'youtube':
            result = youtube(args.post_id, args.start, args.end, token, args.retention)
        else:
            result = instagram(args.post_id, args.version, token, args.metrics)
        result = store(args.db, result)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
