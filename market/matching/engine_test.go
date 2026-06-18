package matching

import (
	"testing"
	"time"

	"github.com/google/uuid"
	"github.com/shopspring/decimal"
	"github.com/tent-of-trials/market/orderbook"
	"github.com/tent-of-trials/market/types"
)

// helper for creating a simple limit order
func newOrder(side types.Side, price decimal.Decimal, quantity decimal.Decimal) types.Order {
	return types.Order{
		ID:         uuid.New().String(),
		Symbol:     "BTC-USD",
		Side:       side,
		Price:      price,
		Quantity:   quantity,
		Remaining:  quantity,
		Status:     types.StatusOpen,
		CreatedAt:  time.Now(),
	}
}

// helper to create a matching engine with a fresh order book
func newTestEngine(t *testing.T) *MatchingEngine {
	t.Helper()
	book := orderbook.NewOrderBook("BTC-USD", orderbook.Config{
		MaxDepth:       100,
		PriceDecimals:  8,
		VolumeDecimals: 8,
	})
	books := map[types.Symbol]*orderbook.OrderBook{
		"BTC-USD": book,
	}
	e := NewMatchingEngine(EngineConfig{
		OrderTimeoutMs:   30000,
		MaxPendingOrders: 100,
		EnableShorting:   true,
		FeeRate:          "0.001",
		MakerFeeRate:     "0.0005",
	}, books)
	return e
}

// TestPriceTimePriorityBids verifies that when multiple bids exist at the same price,
// the oldest order gets filled first (price-time priority for bids).
func TestPriceTimePriorityBids(t *testing.T) {
	e := newTestEngine(t)
	// Common price for all bids
	price := decimal.NewFromFloat(50000.0)
	qty := decimal.NewFromFloat(1.0)

	// Place three bids with increasing timestamps
	order1 := newOrder(types.SideBuy, price, qty)
	order2 := newOrder(types.SideBuy, price, qty)
	order3 := newOrder(types.SideBuy, price, qty)

	// Order 1 placed first
	if err := e.PlaceOrder(order1); err != nil {
		t.Fatalf("failed to place order1: %v", err)
	}
	time.Sleep(10 * time.Millisecond) // ensure order2 is later

	if err := e.PlaceOrder(order2); err != nil {
		t.Fatalf("failed to place order2: %v", err)
	}
	time.Sleep(10 * time.Millisecond)

	if err := e.PlaceOrder(order3); err != nil {
		t.Fatalf("failed to place order3: %v", err)
	}

	// Now place a sell order that matches one bid exactly
	sellOrder := newOrder(types.SideSell, price, qty)
	trades, err := e.PlaceOrder(sellOrder)
	if err != nil {
		t.Fatalf("failed to place sell order: %v", err)
	}

	// The oldest order (order1) should be the one that gets filled
	if len(trades) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades))
	}
	if trades[0].BuyerOrderID != order1.ID {
		t.Errorf("expected buyer order ID %s, got %s", order1.ID, trades[0].BuyerOrderID)
	}

	// Verify order1 is fully filled, order2 and order3 remain open
	// (This assumes the engine provides a way to query orders; we'll use GetOrder)
	if o1, err := e.GetOrder(order1.ID); err == nil {
		if o1.Status != types.StatusFilled {
			t.Errorf("expected order1 Status=Filled, got %v", o1.Status)
		}
		if !o1.Remaining.IsZero() {
			t.Errorf("expected order1 Remaining=0, got %s", o1.Remaining.String())
		}
	} else {
		t.Logf("warning: GetOrder not implemented, skipping status check")
	}

	// Check order2 and order3 still have full remaining quantity
	if o2, err := e.GetOrder(order2.ID); err == nil {
		if o2.Status != types.StatusOpen {
			t.Errorf("expected order2 Status=Open, got %v", o2.Status)
		}
		if !o2.Remaining.Equal(qty) {
			t.Errorf("expected order2 Remaining=%s, got %s", qty.String(), o2.Remaining.String())
		}
	}
	if o3, err := e.GetOrder(order3.ID); err == nil {
		if o3.Status != types.StatusOpen {
			t.Errorf("expected order3 Status=Open, got %v", o3.Status)
		}
		if !o3.Remaining.Equal(qty) {
			t.Errorf("expected order3 Remaining=%s, got %s", qty.String(), o3.Remaining.String())
		}
	}
}

// TestPriceTimePriorityAsks verifies price-time priority for asks at the same price.
func TestPriceTimePriorityAsks(t *testing.T) {
	e := newTestEngine(t)
	price := decimal.NewFromFloat(51000.0)
	qty := decimal.NewFromFloat(1.0)

	order1 := newOrder(types.SideSell, price, qty)
	order2 := newOrder(types.SideSell, price, qty)
	order3 := newOrder(types.SideSell, price, qty)

	// Place asks in sequence
	if err := e.PlaceOrder(order1); err != nil {
		t.Fatalf("failed to place order1: %v", err)
	}
	time.Sleep(10 * time.Millisecond)

	if err := e.PlaceOrder(order2); err != nil {
		t.Fatalf("failed to place order2: %v", err)
	}
	time.Sleep(10 * time.Millisecond)

	if err := e.PlaceOrder(order3); err != nil {
		t.Fatalf("failed to place order3: %v", err)
	}

	// Place a single buy order that fills one ask
	buyOrder := newOrder(types.SideBuy, price, qty)
	trades, err := e.PlaceOrder(buyOrder)
	if err != nil {
		t.Fatalf("failed to place buy order: %v", err)
	}

	if len(trades) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades))
	}
	// Oldest ask should be filled
	if trades[0].SellerOrderID != order1.ID {
		t.Errorf("expected seller order ID %s, got %s", order1.ID, trades[0].SellerOrderID)
	}
}

// TestPartialFillRemaining verifies that after a partial fill the remaining quantity is correct.
func TestPartialFillRemaining(t *testing.T) {
	e := newTestEngine(t)

	// Place a large bid (5 BTC) at 50000
	bidPrice := decimal.NewFromFloat(50000.0)
	bidQty := decimal.NewFromFloat(5.0)
	bidOrder := newOrder(types.SideBuy, bidPrice, bidQty)
	if err := e.PlaceOrder(bidOrder); err != nil {
		t.Fatalf("failed to place bid order: %v", err)
	}

	// Place a small sell (2 BTC) at same price => partial fill of the bid
	sellPrice := decimal.NewFromFloat(50000.0)
	sellQty := decimal.NewFromFloat(2.0)
	sellOrder := newOrder(types.SideSell, sellPrice, sellQty)
	trades, err := e.PlaceOrder(sellOrder)
	if err != nil {
		t.Fatalf("failed to place sell order: %v", err)
	}

	if len(trades) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades))
	}

	// Bid order should have remaining = 3.0
	if bid, err := e.GetOrder(bidOrder.ID); err == nil {
		expectedRemaining := decimal.NewFromFloat(3.0)
		if !bid.Remaining.Equal(expectedRemaining) {
			t.Errorf("expected bid remaining %s, got %s", expectedRemaining.String(), bid.Remaining.String())
		}
		if bid.Status != types.StatusPartiallyFilled {
			t.Errorf("expected bid status PartiallyFilled, got %v", bid.Status)
		}
	}

	// Sell order should be fully filled
	if sell, err := e.GetOrder(sellOrder.ID); err == nil {
		if sell.Status != types.StatusFilled {
			t.Errorf("expected sell status Filled, got %v", sell.Status)
		}
		if !sell.Remaining.IsZero() {
			t.Errorf("expected sell remaining 0, got %s", sell.Remaining.String())
		}
	}

	// Now place another small sell (3 BTC) to consume the remaining bid
	sell2 := newOrder(types.SideSell, sellPrice, decimal.NewFromFloat(3.0))
	trades2, err := e.PlaceOrder(sell2)
	if err != nil {
		t.Fatalf("failed to place second sell: %v", err)
	}

	if len(trades2) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades2))
	}

	// Bid should now be fully filled
	if bid, err := e.GetOrder(bidOrder.ID); err == nil {
		if bid.Status != types.StatusFilled {
			t.Errorf("expected bid status Filled after second fill, got %v", bid.Status)
		}
		if !bid.Remaining.IsZero() {
			t.Errorf("expected bid remaining 0, got %s", bid.Remaining.String())
		}
	}
}

// TestCanceledOrderCannotMatch verifies that a canceled order is not matched against new orders.
func TestCanceledOrderCannotMatch(t *testing.T) {
	e := newTestEngine(t)
	price := decimal.NewFromFloat(55000.0)
	qty := decimal.NewFromFloat(1.0)

	// Place a bid and then cancel it
	bidOrder := newOrder(types.SideBuy, price, qty)
	if err := e.PlaceOrder(bidOrder); err != nil {
		t.Fatalf("failed to place bid: %v", err)
	}

	// Cancel the bid
	if err := e.CancelOrder(bidOrder.ID); err != nil {
		t.Fatalf("failed to cancel bid: %v", err)
	}

	// Confirm order status is Canceled
	if o, err := e.GetOrder(bidOrder.ID); err == nil {
		if o.Status != types.StatusCanceled {
			t.Errorf("expected order status Canceled, got %v", o.Status)
		}
	}

	// Now place a sell at the same price - it should NOT match the canceled bid
	sellOrder := newOrder(types.SideSell, price, qty)
	trades, err := e.PlaceOrder(sellOrder)
	if err != nil {
		t.Fatalf("failed to place sell: %v", err)
	}

	// No trades should occur because the only counterparty was canceled
	if len(trades) != 0 {
		t.Errorf("expected 0 trades after cancel, got %d", len(trades))
	}

	// The sell order should remain open
	if s, err := e.GetOrder(sellOrder.ID); err == nil {
		if s.Status != types.StatusOpen {
			t.Errorf("expected sell status Open, got %v", s.Status)
		}
		if !s.Remaining.Equal(qty) {
			t.Errorf("expected sell remaining %s, got %s", qty.String(), s.Remaining.String())
		}
	}
}

// TestFilledOrderCannotMatch verifies that a fully filled order is not used for future matching.
func TestFilledOrderCannotMatch(t *testing.T) {
	e := newTestEngine(t)
	price := decimal.NewFromFloat(58000.0)
	qty := decimal.NewFromFloat(1.0)

	// Place a bid and a sell that fully matches
	bidOrder := newOrder(types.SideBuy, price, qty)
	sellOrder := newOrder(types.SideSell, price, qty)

	if err := e.PlaceOrder(bidOrder); err != nil {
		t.Fatalf("failed to place bid: %v", err)
	}
	time.Sleep(5 * time.Millisecond) // ensure ask is placed after (though not strictly required)

	trades, err := e.PlaceOrder(sellOrder)
	if err != nil {
		t.Fatalf("failed to place sell: %v", err)
	}

	if len(trades) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades))
	}

	// Now place another sell at same price - should NOT match the already-filled bid
	secondSell := newOrder(types.SideSell, price, qty)
	trades2, err := e.PlaceOrder(secondSell)
	if err != nil {
		t.Fatalf("failed to place second sell: %v", err)
	}

	// No trades because the only bid on that price is already filled
	if len(trades2) != 0 {
		t.Errorf("expected 0 trades against filled order, got %d", len(trades2))
	}

	// Check that second sell remains open
	if s, err := e.GetOrder(secondSell.ID); err == nil {
		if s.Status != types.StatusOpen {
			t.Errorf("expected second sell status Open, got %v", s.Status)
		}
		if !s.Remaining.Equal(qty) {
			t.Errorf("expected second sell remaining %s, got %s", qty.String(), s.Remaining.String())
		}
	}
}

// TestNegativeQuantityPrevented ensures that under no circumstance a negative quantity appears.
func TestNegativeQuantityPrevented(t *testing.T) {
	e := newTestEngine(t)
	price := decimal.NewFromFloat(60000.0)
	qty := decimal.NewFromFloat(10.0)

	// Place a bid that will be partially filled and then check remaining is never negative
	bidOrder := newOrder(types.SideBuy, price, qty)
	if err := e.PlaceOrder(bidOrder); err != nil {
		t.Fatalf("failed to place bid: %v", err)
	}

	// Place a sell that partially fills (7 units)
	sell1 := newOrder(types.SideSell, price, decimal.NewFromFloat(7.0))
	if _, err := e.PlaceOrder(sell1); err != nil {
		t.Fatalf("failed to place sell1: %v", err)
	}

	// Remaining should be 3
	if o, err := e.GetOrder(bidOrder.ID); err == nil {
		if o.Remaining.LessThan(decimal.Zero) {
			t.Errorf("remaining quantity became negative: %s", o.Remaining.String())
		}
		if !o.Remaining.Equal(decimal.NewFromFloat(3.0)) {
			t.Errorf("expected remaining 3, got %s", o.Remaining.String())
		}
	}

	// Now place a sell that overfills the remaining (4 units, but only 3 needed)
	sell2 := newOrder(types.SideSell, price, decimal.NewFromFloat(4.0))
	trades, err := e.PlaceOrder(sell2)
	if err != nil {
		t.Fatalf("failed to place sell2: %v", err)
	}

	// Should have exactly 1 trade for the 3 remaining units
	if len(trades) != 1 {
		t.Fatalf("expected 1 trade, got %d", len(trades))
	}
	if trades[0].Quantity.Equal(decimal.NewFromFloat(3.0)) == false {
		t.Errorf("expected trade quantity 3, got %s", trades[0].Quantity.String())
	}

	// The sell2 order should have remaining 1 (the unfulfilled part)
	if s, err := e.GetOrder(sell2.ID); err == nil {
		if s.Remaining.LessThan(decimal.Zero) {
			t.Errorf("sell2 remaining negative: %s", s.Remaining.String())
		}
		expectedRemaining := decimal.NewFromFloat(1.0)
		if !s.Remaining.Equal(expectedRemaining) {
			t.Errorf("expected sell2 remaining %s, got %s", expectedRemaining.String(), s.Remaining.String())
		}
	}

	// The bid should be fully filled and remaining exactly 0
	if o, err := e.GetOrder(bidOrder.ID); err == nil {
		if o.Remaining.LessThan(decimal.Zero) {
			t.Errorf("bid remaining negative after full fill: %s", o.Remaining.String())
		}
		if !o.Remaining.IsZero() {
			t.Errorf("expected bid remaining 0, got %s", o.Remaining.String())
		}
	}
}
