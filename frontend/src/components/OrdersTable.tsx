import React, { useState, useEffect, useCallback } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import type {
  ColDef,
  ValueFormatterParams
} from 'ag-grid-community';
import DataGrid from '../dashboard_v2/components/DataGrid';

interface OrderData {
  order_id: string;
  symbol: string;
  signal: string;
  entry_price: number;
  current_price: number; // Placeholder for now, will come from live data
  target_price: number;
  stoploss_price: number;
  quantity: number;
  status: string;
  pnl: number; // Placeholder for now, will be calculated
}

const OrdersTable: React.FC = () => {
  const [orders, setOrders] = useState<OrderData[]>([]);

  useEffect(() => {
    const fetchOrders = async () => {
      try {
        const response = await axios.get(`${API_BASE}/debug/orders`);
        setOrders(response.data);
      } catch (error) {
        console.error("Error fetching orders:", error);
      }
    };

    fetchOrders(); // Initial fetch
    const interval = setInterval(fetchOrders, 2000); // Refresh every 2 seconds
    return () => clearInterval(interval); // Cleanup on unmount
  }, []);

  const columnDefs: ColDef<OrderData>[] = [
    { headerName: 'Order ID', field: 'order_id', flex: 1, minWidth: 100 },
    { headerName: 'Symbol', field: 'symbol', flex: 1, minWidth: 80 },
    { headerName: 'Signal', field: 'signal', flex: 1, minWidth: 80 },
    { 
      headerName: 'Entry', 
      field: 'entry_price', 
      flex: 1, 
      minWidth: 70,
      valueFormatter: (params: ValueFormatterParams<OrderData>) => params.value ? params.value.toFixed(2) : '0.00'
    },
    { 
      headerName: 'Current', 
      field: 'current_price', 
      flex: 1, 
      minWidth: 70,
      valueFormatter: (params: ValueFormatterParams<OrderData>) => params.value ? params.value.toFixed(2) : '0.00'
    },
    { 
      headerName: 'Target', 
      field: 'target_price', 
      flex: 1, 
      minWidth: 70,
      valueFormatter: (params: ValueFormatterParams<OrderData>) => params.value ? params.value.toFixed(2) : '0.00'
    },
    { 
      headerName: 'Stoploss', 
      field: 'stoploss_price', 
      flex: 1, 
      minWidth: 70,
      valueFormatter: (params: ValueFormatterParams<OrderData>) => params.value ? params.value.toFixed(2) : '0.00'
    },
    { headerName: 'Qty', field: 'quantity', flex: 1, minWidth: 50 },
    { headerName: 'Status', field: 'status', flex: 1, minWidth: 80 },
    { 
      headerName: 'PnL', 
      valueGetter: (params) => {
        if (!params.data) return 0;
        return (params.data.current_price - params.data.entry_price) * params.data.quantity;
      },
      flex: 1, 
      minWidth: 70,
      valueFormatter: (params: ValueFormatterParams<OrderData>) => params.value ? params.value.toFixed(2) : '0.00',
      cellClass: (params) => params.value >= 0 ? 'text-emerald-600 font-bold' : 'text-rose-600 font-bold'
    },
  ];
  
  const onGridReady = useCallback(() => {
    // DataGrid will auto-fit columns on grid ready.
  }, []);

  const getRowId = (params: { data: OrderData }) => String(params.data.order_id);

  return (
    <div className="text-slate-700 font-sans">
      <h2 className="text-xl font-bold mb-4 text-slate-900">ORDERS</h2>
      {orders.length === 0 ? (
        <div className="border border-slate-200 rounded-lg overflow-hidden" style={{ height: 250, width: '100%' }}>
          <div className="flex items-center justify-center h-full text-slate-500 text-lg">
            No Active Orders
          </div>
        </div>
      ) : (
        <div style={{ height: 250, width: '100%' }}>
          <DataGrid<OrderData>
            rowData={orders}
            columnDefs={columnDefs}
            getRowId={getRowId}
            animateRows
            suppressRowClickSelection
            rowHeight={28}
            headerHeight={30}
            emptyMessage="No active orders"
          />
        </div>
      )}
    </div>
  );
};

export default OrdersTable;