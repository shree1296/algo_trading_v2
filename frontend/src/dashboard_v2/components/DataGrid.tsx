import { useCallback, useMemo, type CSSProperties } from 'react';
import { AgGridReact } from 'ag-grid-react';
import {
  ModuleRegistry,
  AllCommunityModule,
  type ColDef,
  type GridOptions,
  type GridReadyEvent,
} from 'ag-grid-community';
import 'ag-grid-community/styles/ag-grid.css';
import 'ag-grid-community/styles/ag-theme-alpine.css';

ModuleRegistry.registerModules([AllCommunityModule]);

export interface DataGridProps<TData extends object> {
  rowData: TData[];
  columnDefs: ColDef<TData>[];
  defaultColDef?: ColDef<TData>;
  getRowId?: (params: { data: TData }) => string;
  onGridReady?: (event: GridReadyEvent<TData>) => void;
  emptyMessage?: string;
  className?: string;
  theme?: string;
  style?: CSSProperties;
  height?: number | string;
  animateRows?: boolean;
  suppressRowClickSelection?: boolean;
  pagination?: boolean;
  rowHeight?: number;
  headerHeight?: number;
  gridOptions?: Partial<GridOptions<TData>>;
}

export default function DataGrid<TData extends object>({
  rowData,
  columnDefs,
  defaultColDef,
  getRowId,
  onGridReady,
  emptyMessage,
  className,
  style,
  height = '100%',
  theme = 'ag-theme-alpine',
  animateRows = false,
  suppressRowClickSelection = false,
  pagination = false,
  rowHeight,
  headerHeight,
  gridOptions,
}: DataGridProps<TData>) {
  const mergedDefaultColDef = useMemo<ColDef<TData>>(
    () => ({
      sortable: true,
      filter: true,
      resizable: true,
      ...defaultColDef,
    }),
    [defaultColDef]
  );

  const handleGridReady = useCallback(
    (event: GridReadyEvent<TData>) => {
      event.api.sizeColumnsToFit();
      onGridReady?.(event);
    },
    [onGridReady]
  );

  const overlayNoRowsTemplate = useMemo(
    () =>
      emptyMessage
        ? `<span style="padding: 16px; color: #94A3B8; font-size: 13px;">${emptyMessage}</span>`
        : undefined,
    [emptyMessage]
  );

  return (
    <div
      className={`${theme}${className ? ` ${className}` : ''}`}
      style={{ width: '100%', height, ...style }}
    >
      <AgGridReact<TData>
        rowData={rowData}
        columnDefs={columnDefs}
        defaultColDef={mergedDefaultColDef}
        getRowId={getRowId}
        onGridReady={handleGridReady}
        animateRows={animateRows}
        suppressRowClickSelection={suppressRowClickSelection}
        pagination={pagination}
        rowHeight={rowHeight}
        headerHeight={headerHeight}
        overlayNoRowsTemplate={overlayNoRowsTemplate}
        {...gridOptions}
      />
    </div>
  );
}
