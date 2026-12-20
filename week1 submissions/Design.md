# Design notes

Name: Vipul Bansal  
Week: 01 

## Data structures 

So what i did is i maintained 
1. Two dictionaries self.bids and self.asks with keys as Price and values as a dictionary with key datatype as Order_id and datatype of values as Order.

Reason :- Because dictionaries are FIFO data structures so whenever i iterate my inner dictionary for a specific price it will output order based on its order of input 

2. I mained two sorted list using bisect which will order the prices of bids and asks seperately (ascending for asks and descending for bids). Both are named as self.bids_prices and self.asks_prices in my code.

Reason :- I will iterate prices based on these lists and then i will iterate order using my dictionaries for FIFO and best price first. 

3. I maintained one more dictionary combined for bids and asks with the key datatype as Order_id and Values datatype as Order which will allow me to Search Order_id easily for the cancel function and order count. It is named as self.Order_dict in my code. 

### Complexity (m = price levels per side, n = max orders at a single price level)

| Operation | Cost (Worst-Case) | Why |
| :--- | :--- | :--- |
| `submit` | `O(m * n + m^2)` | Matching iterates through crossed price levels and copies order IDs per visited level (`list(order_book[price])` is `O(n)` per level), giving `O(m * n)`. Removing each emptied level via `price_book.remove(price)` shifts elements in a Python `list`, adding `O(m^2)` when sweeping the book. Resting a non-crossing limit order still costs `O(m)` due to `price not in *_prices` and `bisect.insort(...)`. |
| `cancel` | `O(m)` (`O(1)` avg if level stays non-empty) | Dictionary lookup and deletion in `Order_dict` and `bids[price]`/`asks[price]` are `O(1)` average, but emptying a price level calls `*_prices.remove(price)` on a Python `list`, which takes `O(m)`. |
| `top` | `O(n)` | Reading `bids_prices[0]` and `asks_prices[0]` is `O(1)`, but summing `v.qty` across all resting orders at the best bid and best ask takes `O(n)`. |
| `depth(k)` | `O(n * min(m, k))` | Iterates over up to `min(m, k)` price levels per side and sums `v.qty` across all orders at each visited level. |



I think in my code there is a lot of room to improve first is should maintain total_count of qty for each price level so that top and dept become effecient and i should try using sorted dict instead of sorted list because sorted list takes O(n) time for deletion.