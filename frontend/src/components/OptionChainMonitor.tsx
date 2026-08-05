import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { API_BASE } from '../config/api';
import DataGrid from '../dashboard_v2/components/DataGrid';
import type { ColDef, GridReadyEvent, ValueFormatterParams, CellClassParams, CellStyle } from 'ag-grid-community';
import type { IndexOptionChainData, IndexOptionChainEntry } from '../hooks/useIndexStream';

interface Props {
  title: string;
  chainData: IndexOptionChainData | null;
  expiryApiPath: string;
  /** Backend analytics for PCR and Max Pain summary */
  pcr: number | null;
  maxPain: number | null;
}

const OptionChainMonitor: React.FC<Props> = ({ title, chainData, expiryApiPath, pcr, maxPain }) => {
  const [expiries, setExpiries] = useState<string[]>([]);
  const [selectedExpiry, setSelectedExpiry] = useState<string>('');
  const gridApiRef = useRef<any>(null);
  const data = chainData?.chain ?? [];
  const atm = chainData?.atm ?? 0;

  // Fetch expiries on mount
  useEffect(() => {
    const fetchExpiries = async () => {
      try {
        const resp = await axios.get(`${API_BASE}${expiryApiPath}`);
        setExpiries(resp.data.expiries);
        if (resp.data.expiries.length > 0) {
          setSelectedExpiry(resp.data.expiries[0]);
        }
      } catch (error) {
        console.error(`Error fetching ${title} expiries:`, error);
      }
    };
    fetchExpiries();
  }, [expiryApiPath, title]);

  // Scroll to ATM strike on data change
  useEffect(() => {
    if (!gridApiRef.current || !atm || !data.length) return;
    const api = gridApiRef.current;
    let atmIndex = -1;
    api.forEachNode((node: any) => {
      if (node.data?.strike === atm) {
        atmIndex = node.rowIndex;
      }
    });
    if (atmIndex >= 0) {
      api.ensureIndexVisible(atmIndex, 'middle');
    }
  }, [data, atm]);

  const columnDefs: ColDef<IndexOptionChainEntry>[] = [
    {
      headerName: 'CE OI',
      field: 'ce_oi',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
    {
      headerName: 'CE ΔOI',
      field: 'ce_oi_change',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
    {
      headerName: 'CE Vol',
      field: 'ce_volume',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
    {
      headerName: 'CE LTP',
      field: 'ce_ltp',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toFixed(2),
    },
    {
      headerName: 'IV',
      field: 'iv',
      sortable: true,
      width: 80,
      valueFormatter: (p: ValueFormatterParams) => (p.value != null ? `${p.value.toFixed(1)}%` : '--'),
    },
    {
      headerName: 'Strike',
      field: 'strike',
      sortable: true,
      width: 100,
      cellStyle: (params: CellClassParams<IndexOptionChainEntry>): CellStyle => {
        const isAtm = params.value === atm;
        return {
          fontWeight: 'bold',
          backgroundColor: isAtm ? '#fff3cd' : undefined,
          borderLeft: isAtm ? '3px solid #f59e0b' : undefined,
          borderRight: isAtm ? '3px solid #f59e0b' : undefined,
        };
      },
    },
    {
      headerName: 'IV',
      field: 'iv',
      sortable: true,
      width: 80,
      valueFormatter: (p: ValueFormatterParams) => (p.value != null ? `${p.value.toFixed(1)}%` : '--'),
      // Only show IV on put side if there's a separate column — for now it's the same field
    },
    {
      headerName: 'PE LTP',
      field: 'pe_ltp',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toFixed(2),
    },
    {
      headerName: 'PE Vol',
      field: 'pe_volume',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
    {
      headerName: 'PE ΔOI',
      field: 'pe_oi_change',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
    {
      headerName: 'PE OI',
      field: 'pe_oi',
      sortable: true,
      width: 100,
      valueFormatter: (p: ValueFormatterParams) => (p.value ?? 0).toLocaleString(),
    },
  ];

  const onGridReady = (params: GridReadyEvent) => {
    gridApiRef.current = params.api;
    params.api.sizeColumnsToFit();
  };

  const getRowId = (params: { data: IndexOptionChainEntry }) =>
    `${params.data.strike}-${params.data.expiry}`;

  if (!data || data.length === 0) {
    return (
      <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-bold text-slate-900">{title} Option Chain</h3>
        </div>
        <div className="flex items-center justify-center h-[300px] text-slate-400 text-sm font-bold uppercase tracking-widest">
          Waiting for market data...
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
      {/* Header */}
      <div className="flex justify-between items-center mb-4">
        <h3 className="text-lg font-bold text-slate-900">{title} Option Chain</h3>
        <div className="relative">
          <select
            value={selectedExpiry}
            onChange={(e) => setSelectedExpiry(e.target.value)}
            className="block appearance-none bg-white border border-slate-200 text-slate-700 py-2 px-3 pr-8 rounded-lg leading-tight focus:outline-none focus:border-emerald-500 text-sm"
          >
            {expiries.map((expiry) => (
              <option key={expiry} value={expiry}>
                {new Date(expiry).toLocaleDateString('en-IN', {
                  day: '2-digit',
                  month: 'short',
                })}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* PCR & Max Pain Summary */}
      <div className="flex gap-6 mb-4 text-xs">
        <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
          <span className="text-slate-500 font-bold uppercase tracking-widest">PCR: </span>
          <span className="text-slate-900 font-bold font-mono">{pcr != null ? pcr.toFixed(2) : '--'}</span>
        </div>
        <div className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-2">
          <span className="text-slate-500 font-bold uppercase tracking-widest">Max Pain: </span>
          <span className="text-slate-900 font-bold font-mono">{maxPain != null ? maxPain.toLocaleString() : '--'}</span>
        </div>
      </div>

      <div className="rounded-lg overflow-hidden border border-slate-200" style={{ height: 450, width: '100%' }}>
        <DataGrid<IndexOptionChainEntry>
          rowData={data}
          columnDefs={columnDefs}
          onGridReady={onGridReady}
          getRowId={getRowId}
          animateRows
          rowHeight={35}
          headerHeight={32}
          theme="ag-theme-alpine"
          style={{ height: '100%', width: '100%' }}
        />
      </div>
    </div>
  );
};

export default OptionChainMonitor;

