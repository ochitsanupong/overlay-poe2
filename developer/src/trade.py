"""Links to the official trade site with the search filled in. Opens in the player's own browser; this program does not search or buy.

The numbers of the modifiers are those of the trade site (list: Exiled Exchange 2, MIT License).
"""
import json
from urllib.parse import quote

SITE = 'https://www.pathofexile.com/trade2'


USES = 'pseudo.pseudo_number_of_uses_remaining'      # of tablets
FULL = 10       # uses of a new tablet


def unused(least=FULL):
    """Filter for tablets with this many uses left."""
    return {'id': USES, 'value': {'min': least}}


def search(league, type=None, name=None, maps=None, rarity=None, corrupted=None, groups=None, identified=None, category=None):
    """groups: of modifiers, as the site writes them; cheapest first, only what can be bought at once"""
    query = {'status': {'option': 'securable'}, 'stats': groups or [{'type': 'and', 'filters': []}]}
    if type:
        query['type'] = type
    if name:
        query['name'] = name
    filters = {}
    if maps:
        filters['map_filters'] = {'filters': {k: {'min': v} for k, v in maps.items()}}
    kind = {k: {'option': v} for k, v in (('rarity', rarity), ('category', category)) if v}
    if kind:
        filters['type_filters'] = {'filters': kind}
    misc = {k: {'option': str(v).lower()} for k, v in (('corrupted', corrupted), ('identified', identified)) if v is not None}
    if misc:
        filters['misc_filters'] = {'filters': misc}
    if filters:
        query['filters'] = filters
    return f'{SITE}/search/poe2/{quote(league)}?q=' + quote(json.dumps({'query': query, 'sort': {'price': 'asc'}}, separators=(',', ':')))


def exchange(league, want, have='chaos'):
    q = {'exchange': {'status': {'option': 'online'}, 'have': [have], 'want': [want]}}
    return f'{SITE}/exchange/poe2/{quote(league)}?q=' + quote(json.dumps(q, separators=(',', ':')))
