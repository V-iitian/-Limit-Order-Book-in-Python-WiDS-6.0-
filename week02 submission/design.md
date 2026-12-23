# Design notes

Name: Vipul Bansal   
Week: 02 

## Research Question for week 04 
I will do the **B option** (Does order-flow imbalance (OFI) add anything beyond depth imbalance?) but will try to implement and research on both B and **C Option**(Is the signal market more predictable than the control market?). 

## Design changes in the book.py from week 01 

1. First I made changes to my data structures of week 01 as i wrote in design.md of first week in the what i can do better. 
I used sorted dict [keys were prices and values were total qty for that price] instead of list and bisect for storing prices of bids and asks in the required order. // final time complexity of each function is written in week1 folder

2. I implemented IOC and FOK and that's was not a big deal after changing sorted list to sorted dict and modified was easy because of self.order_dict (more details are given below)

## Implementation details 
For IOC i used the same implementation as LIMIT just instead of resting remaining orders. I cancelled them and didn't store those order into my data structures. 

For FOK sorted_dict really helped since i calculated total_qty of the orders whose prices <= order.price and compared it against order.price and after that i followed the implementation of LIMIT price and there will be no case in which this order will be partial so it will not hit that if statement in my book.submit() fucntion. 

FOK scan cost O(m) cost in the worst case where m = price level at each side. 

for modify i just checked the order_id in my self.Order_dict // creating this dict was very helpful for this fucntion. 
then after that i just modified data in my structure whenever needed. 

Also i deleted my order from my structures that checks for FIFO and then add it again with updated parameters so it automatically add my Modified_order at the last. 



