### Complexity (m = price levels per side, n = max orders at a single price level)

| Operation | Previous (`bisect` list) | Current (`SortedDict` + cached qty) | Improvement |
| :--- | :--- | :--- | :--- |
| `submit` (full sweep) | `O(m * n + m^2)` | `O(m * n + m log m)` | Eliminated `O(m^2)` list-shift deletions when clearing levels |
| `submit` (resting limit) | `O(m)` | `O(log m)` (`O(1)` avg if level exists) | Removed linear membership check and `bisect.insort` shifting |
| `cancel` | `O(m)` (`O(1)` avg if level stays non-empty) | `O(log m)` (`O(1)` avg if level stays non-empty) | Emptying a level no longer shifts a Python `list` |
| `modify` | N/A (`O(m)` under old design) | `O(log m)` (`O(1)` avg if old stays non-empty & new exists) | Logarithmic price-level updates with `O(1)` FIFO re-insertion |
| `top` | `O(n)` | `O(1)` | Cached level quantities eliminate summing across orders at best bid/ask |
| `depth(k)` | `O(n * min(m, k))` | `O(min(m, k) * log m)` | Removed dependence on `n` (orders per level) via cached quantities |
