from skincheck import *
stats,errors=measure()
assert max(errors.values())<=3,'seam error'
assert max(abs(x-stats['face']).max() for x in stats.values())<=5,'median mismatch'
