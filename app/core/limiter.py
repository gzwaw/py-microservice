# ogranicznik liczby połączeń do api
# przechowuje dane w pamięci

from slowapi import Limiter
from slowapi.util import get_remote_address

# key_func=get_remote_address - rozpoznawanie użytkownika po IP.
# gdyby postawić to za load balancerem to czytały IP balancera
# i trzebaby czytać IP z nagłówka X-Forwarded-For
# request.headers.get("X-Forwarded-For") 
# dla większej ilości kontenerów użyć bardziej globalnego cache
# np Redis
limiter = Limiter(key_func=get_remote_address)