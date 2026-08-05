import { useEffect, useRef, useCallback } from "react";
import type {
    ColDef,
    GridReadyEvent,
    ValueFormatterParams,
    CellClassParams,
    CellStyle
} from "ag-grid-community";
import DataGrid from "../dashboard_v2/components/DataGrid";

interface OptionData {
    strike: number;
    ce_ltp: number;
    ce_oi: number;
    ce_volume: number;
    pe_ltp: number;
    pe_oi: number;
    pe_volume: number;
}

interface Props {
    title: string;
    data: OptionData[];
    atm?: number;
    hasData?: boolean;
}

export default function OptionChainTable({
    title,
    data,
    atm,
    hasData
}: Props) {
    const gridApiRef = useRef<any>(null);

    const columnDefs: ColDef<OptionData>[] = [
        {
            headerName: "CE OI",
            field: "ce_oi",
            sortable: true,
            filter: true
        },
        {
            headerName: "CE Volume",
            field: "ce_volume",
            sortable: true,
            filter: true
        },
        {
            headerName: "CE LTP",
            field: "ce_ltp",
            sortable: true,
            filter: true,
            valueFormatter: (params: ValueFormatterParams<OptionData>) => {
                return params.value ? params.value.toFixed(2) : "0.00";
            }
        },
        {
            headerName: "Strike",
            field: "strike",
            sortable: true,
            filter: true,
            cellStyle: (params: CellClassParams<OptionData>): CellStyle => {
                if (params.value === atm) {
                    return {
                        fontWeight: "bold",
                        backgroundColor: "#fff3cd"
                    };
                }
                return {
                    fontWeight: "bold"
                };
            }
        },
        {
            headerName: "PE LTP",
            field: "pe_ltp",
            sortable: true,
            filter: true,
            valueFormatter: (params: ValueFormatterParams<OptionData>) => {
                return params.value ? params.value.toFixed(2) : "0.00";
            }
        },
        {
            headerName: "PE Volume",
            field: "pe_volume",
            sortable: true,
            filter: true
        },
        {
            headerName: "PE OI",
            field: "pe_oi",
            sortable: true,
            filter: true
        }
    ];

    const onGridReady = useCallback((params: GridReadyEvent<OptionData>) => {
        gridApiRef.current = params.api;
    }, []);

    const getRowId = (params: { data: OptionData }) => String(params.data.strike);

    useEffect(() => {
        if (!gridApiRef.current || !atm || !data || data.length === 0) return;

        const api = gridApiRef.current;
        let atmIndex = -1;

        api.forEachNode((node: any) => {
            if (node.data?.strike === atm) {
                atmIndex = node.rowIndex;
            }
        });

        if (atmIndex >= 0) {
            api.ensureIndexVisible(atmIndex, "middle");
        }
    }, [data, atm]);

    if (hasData === false && (!data || data.length === 0)) {
        return (
            <div style={{ marginTop: "20px" }}>
                <h3>{title}</h3>
                <div
                    className="ag-theme-alpine"
                    style={{
                        height: 450,
                        width: "100%",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        border: "1px solid #e2e8f0",
                        borderRadius: 8,
                        color: "#94a3b8",
                        fontSize: 13,
                        fontWeight: 700,
                        letterSpacing: "0.08em",
                        textTransform: "uppercase",
                    }}
                >
                    Waiting for market data...
                </div>
            </div>
        );
    }

    return (
        <div style={{ marginTop: "20px" }}>
            <h3>{title}</h3>
            <div style={{ height: 450, width: "100%" }}>
                <DataGrid<OptionData>
                    rowData={data}
                    columnDefs={columnDefs}
                    onGridReady={onGridReady}
                    getRowId={getRowId}
                    animateRows
                    emptyMessage="No option chain data"
                    rowHeight={32}
                    headerHeight={34}
                />
            </div>
        </div>
    );
}