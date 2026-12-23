"""YOUR JOB: implement the Book.

One Book = one symbol. It keeps resting orders on two sides (bids, asks), matches
incoming orders by price-time priority, and reports everything that happens by
calling sink.on_event(<event>) with the dataclasses from lob/events.py.

The tiers below match the grader (python grade.py --tier N). Do them in order.
Read docs/DESIGN.md first: the data-structure discussion there is the
best hint you will get. The authoritative educational rules are in docs/SPECIFICATION.md.
"""
from __future__ import annotations

from .events import (Ack, CancelAck, Filled, ModifyAck, Partial, Reject,  # noqa: F401
                     STPCancel, Trade)
from .types import (DepthLevel, MarketDepth, Order, OrderType, RestingOrder,  # noqa: F401
                    Side, STPMode, TopOfBook)
from collections import defaultdict
import bisect
from sortedcontainers import SortedDict
# just for reference from the .type python file 
# # class Order:
#     id: int
#     side: Side
#     price: int          # ignored for market orders
#     qty: int
#     ts: int
#     type: OrderType = OrderType.LIMIT
#     symbol: str = ""
#     trader_id: int = 0  # 0 = no trader, STP never fires

# class OrderType(Enum):
#     LIMIT = "LIMIT"    # rests if not filled
#     MARKET = "MARKET"  # sweeps at any price, never rests
#     IOC = "IOC"        # fill what you can, kill the rest
#     FOK = "FOK"        # all or nothing
class Book:
    def __init__(self, stp: STPMode = STPMode.NONE) -> None:
        self.stp = stp
        # TODO (Tier 1): choose your data structures.
        #   - How do you keep each side sorted by price (best first)?
        #   - How do you keep FIFO order inside one price level?
        #   - How do you cancel an order by id without scanning the whole book?
        # Think about the complexity of every operation before you start typing.
        """
        so basically my plan is to make two dictionaries Outer one which will keep based on prices and then an inner dictionary indexed on Order_id 
        """

        """
        then creating two list which will keep prices for both bids and Ask in a sorted manner
        """
        self.bids:dict[int,dict[int,Order]] # [Order.price,[order.id,Order]]
        self.asks:dict[int,dict[int,Order]] # [Order.price,[order.id,Order]]
        self.bids =defaultdict(dict)
        self.asks = defaultdict(dict)
        self.bids_prices = SortedDict(lambda x: -x) # needed a descending sorted list 
        self.asks_prices = SortedDict() # needed a ascending sorted list
        self.Order_dict :dict[int,Order]={} # [Order_id,Order]
    # ------------------------------------------------------------------ Tier 1
    def side(self,order):
        if order.side == Side.BUY:
            return (self.asks,self.asks_prices)
        else :
            return (self.bids,self.bids_prices)
        
    def submit(self, order: Order, sink) -> None:
        """Process a new order. Limit and Market for Tier 1; IOC/FOK in Tier 2.

        Order of checks and events (the grader is strict about this):
          1. Reject("invalid price")      if type != MARKET and price <= 0
          2. Reject("invalid quantity")   if qty <= 0
          3. Reject("duplicate order id") if id is already resting in this book
          4. (Tier 2) FOK: Reject("FOK not fillable") if the full qty can't fill now
          5. Ack(order.id)
          6. match against the opposite side; for every fill emit
             Trade(aggressor, resting, resting_price, qty, order.ts) then
             Filled(resting_id) if the resting order is now fully done
          7. if fully filled: Filled(order.id)
             else LIMIT: rest the remainder, and if it traded at all emit Partial(id, remaining)
                  MARKET/IOC: if it traded at all emit Partial(id, remaining), then CancelAck(id)
        """
        if order.type!=OrderType.MARKET and order.price<=0:
            sink.on_event(Reject(order_id=order.id,reason="invalid price"))
            return
        elif order.qty<=0:
            sink.on_event(Reject(order_id=order.id,reason="invalid quantity"))
            return
        elif order.id in self.Order_dict:
            sink.on_event(Reject(order_id=order.id,reason="duplicate order id"))
            return
        # tier 2 not implementing now 
        elif order.type == OrderType.FOK:
            order_book,price_book = self.side(order)
            qty_avl = 0
            for price in price_book:
                if order.side==Side.BUY:
                    if price>order.price: break
                if order.side==Side.SELL:
                    if price<order.price: break
                qty_avl+=price_book[price]
            if qty_avl<order.qty:
                sink.on_event(Reject(order_id=order.id,reason="FOK not fillable"))
                return
        sink.on_event(Ack(order.id))
        order_book,price_book = self.side(order)
        # since dict are FIFO

        st_order_qty = order.qty
        if not price_book:
            if order.type==OrderType.MARKET:sink.on_event(CancelAck(order.id))
            elif order.type==OrderType.LIMIT:
                if order.side==Side.BUY:
                    if order.price not in self.bids_prices:
                        self.bids_prices[order.price] = order.qty
                    else: self.bids_prices[order.price]+=order.qty
                    self.bids[order.price][order.id] = order
                    self.Order_dict[order.id]  = order 
                else:
                    if order.price not in self.asks_prices:
                        self.asks_prices[order.price]=order.qty
                    else: self.asks_prices[order.price]+=order.qty
                    self.asks[order.price][order.id] = order
                    self.Order_dict[order.id]  = order 
            elif order.type == OrderType.IOC:
                sink.on_event(CancelAck(order.id))
        else:
            removeed_prices = []
            for price in price_book :
                if order.type==OrderType.LIMIT or order.type==OrderType.IOC or order.type==OrderType.FOK:
                    if order.side==Side.BUY:
                        if price>order.price: break
                    if order.side==Side.SELL:
                        if price<order.price: break
                for order_id in list(order_book[price]):
                    Order_ = order_book[price][order_id]
                    if Order_.qty < order.qty:
                        sink.on_event(Trade(order.id,Order_.id,Order_.price,Order_.qty,order.ts))
                        sink.on_event(Filled(Order_.id))
                        order.qty-=Order_.qty
                        price_book[Order_.price]-=Order_.qty
                        del order_book[price][order_id]
                        if not order_book[price]:
                            del order_book[price]
                            removeed_prices.append(price)
                        del self.Order_dict[order_id]
                    elif Order_.qty >= order.qty:
                        sink.on_event(Trade(order.id,Order_.id,Order_.price,order.qty,order.ts))
                        if Order_.qty == order.qty :
                            sink.on_event(Filled(order_id))
                            order.qty = 0
                            price_book[Order_.price]-=Order_.qty
                            del order_book[price][order_id]
                            if not order_book[price]:
                                del order_book[price]
                                removeed_prices.append(price)
                            del self.Order_dict[order_id]
                        else: 
                            Order_.qty -=order.qty
                            price_book[Order_.price]-=order.qty
                            order.qty=0
                            # sink.on_event(Partial(order_id,Order_.qty))
                        sink.on_event(Filled(order.id))
                    if order.qty==0: break 
                if order.qty==0: break
            for price in removeed_prices:
                del price_book[price]
            if order.qty!=0:
                if order.type==OrderType.MARKET:
                    if order.qty!=st_order_qty:sink.on_event(Partial(order.id,order.qty))
                    sink.on_event(CancelAck(order.id))
                elif order.type == OrderType.LIMIT:
                    if order.qty!=st_order_qty : sink.on_event(Partial(order.id,order.qty))
                    if order.side==Side.BUY:
                        if order.price not in self.bids_prices:
                            self.bids_prices[order.price]=order.qty
                        else: self.bids_prices[order.price]+=order.qty
                        self.bids[order.price][order.id] = order
                        self.Order_dict[order.id]  = order 
                    else:
                        if order.price not in self.asks_prices:
                            self.asks_prices[order.price]=order.qty
                        else: self.asks_prices[order.price]+=order.qty
                        self.asks[order.price][order.id] = order
                        self.Order_dict[order.id]  = order 
                elif order.type== OrderType.IOC:
                    if order.qty!=st_order_qty :
                        sink.on_event(Partial(order.id,order.qty))
                        sink.on_event(CancelAck(order.id))
                    else:
                        sink.on_event(CancelAck(order.id))

        # raise NotImplementedError("Tier 1: submit")

    def cancel(self, order_id: int, sink) -> None:
        """Remove a resting order. CancelAck(id), or Reject(id, "order not found")."""
        if order_id not in self.Order_dict:
            sink.on_event(Reject(order_id=order_id,reason="order not found"))
        else:
            order = self.Order_dict[order_id]
            order_side = order.side
            price = order.price
            del self.Order_dict[order_id]
            if order_side == Side.BUY:
                del self.bids[price][order_id]
                self.bids_prices[price]-=order.qty
                sink.on_event(CancelAck(order_id))
                if not self.bids[price]:
                    del self.bids[price]
                    del self.bids_prices[price]
            else:
                del self.asks[price][order_id]
                self.asks_prices[price]-=order.qty
                sink.on_event(CancelAck(order_id))
                if not self.asks[price]:
                    del self.asks[price]
                    del self.asks_prices[price]
            

        # raise NotImplementedError("Tier 1: cancel")

    def top(self) -> TopOfBook:
        """Best bid/ask prices and the TOTAL resting qty at each best price."""
        Top = TopOfBook()
        Top.best_bid = self.bids_prices.peekitem(0)[0] if self.bids_prices else None
        Top.best_ask = self.asks_prices.peekitem(0)[0] if self.asks_prices else None
        Top.bid_qty = self.bids_prices[Top.best_bid] if self.bids_prices else 0
        Top.ask_qty = self.asks_prices[Top.best_ask] if self.asks_prices else 0
        return Top
        # raise NotImplementedError("Tier 1: top")

    def depth(self, levels: int) -> MarketDepth:
        """Up to `levels` price levels per side, best first. Each level aggregates
        total qty and the number of orders at that price."""
        # class DepthLevel:
        #     price: int
        #     qty: int
        #     order_count: int
        asks = []
        bids = []
        for i in range(min(levels,len(self.bids_prices))) : ## assuming it is ordered highest to lowest for now 
            price,qty = self.bids_prices.peekitem(i)
            order_count = len(self.bids[price])
            level = DepthLevel(price=price,qty=qty,order_count=order_count)
            bids.append(level)

        for i in range(min(levels,len(self.asks_prices))): ## assuming it is ordered lowest to highest for now  
            price,qty = self.asks_prices.peekitem(i)
            order_count = len(self.asks[price])
            level = DepthLevel(price=price,order_count=order_count,qty=qty)
            asks.append(level)
        dept = MarketDepth(bids=bids,asks=asks)
        return dept
        # raise NotImplementedError("Tier 1: depth")

    def order_count(self) -> int:
        """Number of orders currently resting in this book."""
        return len(self.Order_dict)
        # raise NotImplementedError("Tier 1: order_count")

    # ------------------------------------------------------------------ Tier 2
    def modify(self, order_id: int, new_price: int, new_qty: int, sink) -> None:
        """Reprice and/or resize a RESTING order. Passive: never matches, even if
        the new price crosses. The order goes to the BACK of its (new) queue.
        Check order: not found -> Reject("order not found"); new_qty <= 0 ->
        Reject("invalid quantity"); new_price <= 0 -> Reject("invalid price").
        On success emit ModifyAck(id, new_price, new_qty). No other events."""

        if order_id not in self.Order_dict:
            sink.on_event(Reject(order_id,reason="order not found"))
            return
        if new_qty <= 0 :
            sink.on_event(Reject(order_id,reason='invalid quantity'))
            return
        if new_price <= 0:
            sink.on_event(Reject(order_id,reason="invalid price"))
            return

        sink.on_event(ModifyAck(order_id,new_price,new_qty))

        order = self.Order_dict[order_id]
        if order.side==Side.BUY:
            del self.bids[order.price][order.id]
            self.bids_prices[order.price]-=order.qty
            if not self.bids[order.price]:
                del self.bids[order.price]
                del self.bids_prices[order.price]
            self.bids[new_price][order_id] = order
            if new_price not in self.bids_prices:
                self.bids_prices[new_price]=new_qty
            else: self.bids_prices[new_price]+=new_qty
        else:
            del self.asks[order.price][order.id]
            self.asks_prices[order.price]-=order.qty
            if not self.asks[order.price]:
                del self.asks[order.price]
                del self.asks_prices[order.price]
            self.asks[new_price][order_id] = order
            if new_price not in self.asks_prices:
                self.asks_prices[new_price]=new_qty
            else: self.asks_prices[new_price]+=new_qty
            
        order.price = new_price
        order.qty = new_qty

        # raise NotImplementedError("Tier 2: modify")

    # ------------------------------------------------------------------ Optional Cancel Newest
    # When a nonzero incoming trader ID equals an eligible resting trader ID,
    # emit STPCancel then CancelAck for the aggressor and stop. Earlier trades
    # stay done; resting order untouched; no Partial on STP cancellation.
    # FOK precheck must stop at the first eligible self-order, not skip it.
    # Reject before ACK if insufficient liquidity before that point.
