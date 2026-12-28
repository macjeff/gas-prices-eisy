"""Which node values send a phone or Alexa alert."""
TITLE = 'Gas Prices'
QUIET = ('price',)
# (nodedef, driver, label, bad values or 'count' or 'new' or 'change', words, good values)
RULES = [
    ('controller', 'ST', 'connection', {0}, {0: 'to the price source lost', 1: 'restored'}, (1,)),
    ('fuel', 'GV1', 'price', 'change', {}, ()),
    ('station', 'GV1', 'price', 'change', {}, ()),
]
