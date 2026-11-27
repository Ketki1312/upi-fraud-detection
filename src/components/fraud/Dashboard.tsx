"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  MessageSquareWarning,
  ShieldCheck,
  TrendingUp,
  RefreshCw,
  Play,
  Square,
  Radio,
  Zap,
} from "lucide-react";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import type { DashboardSummary, DashboardTrends } from "@/lib/types";
import {
  Disclaimer,
  EmptyState,
  ErrorState,
  LoadingState,
  fmtDate,
  fmtNumber,
  fmtPct,
  riskClass,
  useAsync,
} from "@/components/fraud/shared";
import { SimpleBarChart } from "@/components/charts/SimpleBarChart";
import { SimplePieChart } from "@/components/charts/SimplePieChart";
import { SimpleLineChart } from "@/components/charts/SimpleLineChart";
import { cn } from "@/lib/utils";

interface TrendsResponse {
  prisma_trends: {
    bucket: string;
    risk_low: number;
    risk_medium: number;
    risk_high: number;
    risk_critical: number;
    fraud_count: number;
    total: number;
    fraud_rate: number;
  }[];
  bucket_mode: "hour" | "day";
  prisma_total: number;
  paysim_benchmark: DashboardTrends | null;
  ml_service_online: boolean;
  disclaimer: string;
}

const KPI_CARDS = [
  {
    id: "total",
    label: "Total predictions",
    icon: Activity,
    color: "text-primary",
  },
  {
    id: "fraud",
    label: "Fraud detected",
    icon: AlertTriangle,
    color: "text-destructive",
  },
  {
    id: "scam",
    label: "Scams detected",
    icon: MessageSquareWarning,
    color: "text-destructive",
  },
  {
    id: "high",
    label: "High / critical risk",
    icon: ShieldCheck,
    color: "text-primary",
  },
  {
    id: "drift",
    label: "Drift status",
    icon: TrendingUp,
    color: "text-accent",
  },
] as const;

// Stream simulation pool with diverse real-world UPI transactions and messages
const SIMULATION_POOL = [
  {
    type: "tx",
    payload: {
      step: 420,
      type: "TRANSFER",
      amount: 145000.0,
      oldbalanceOrg: 145000.0,
      newbalanceOrig: 0.0,
      oldbalanceDest: 0.0,
      newbalanceDest: 145000.0,
    },
    label: "Large Account-Drain Transfer (₹1,45,000)",
  },
  {
    type: "msg",
    payload: {
      text: "URGENT: Bijli connection aaj raat 9 baje cut ho jayega. Turant is link pe bill pay karein: bit.ly/mseb-bill",
      language: "hinglish",
    },
    label: "Hinglish Electricity Disconnection Scam",
  },
  {
    type: "tx",
    payload: {
      step: 420,
      type: "PAYMENT",
      amount: 450.0,
      oldbalanceOrg: 12500.0,
      newbalanceOrig: 12050.0,
      oldbalanceDest: 45000.0,
      newbalanceDest: 45450.0,
    },
    label: "Normal Grocery P2M Payment (₹450)",
  },
  {
    type: "msg",
    payload: {
      text: "बधाई हो! आपका ₹2500 कैशबैक स्वीकृत हुआ है। पैसे प्राप्त करने के लिए तुरंत यह QR कोड स्कैन करें।",
      language: "hi",
    },
    label: "Hindi UPI QR Cashback Scam",
  },
  {
    type: "tx",
    payload: {
      step: 421,
      type: "CASH_OUT",
      amount: 85000.0,
      oldbalanceOrg: 90000.0,
      newbalanceOrig: 5000.0,
      oldbalanceDest: 2000.0,
      newbalanceDest: 87000.0,
    },
    label: "Suspicious Cash-out Velocity (₹85,000)",
  },
  {
    type: "msg",
    payload: {
      text: "Dear Customer, 482910 is your OTP for transaction at Amazon for Rs 899. Never share OTP with anyone.",
      language: "en",
    },
    label: "Legitimate Bank OTP Alert",
  },
  {
    type: "tx",
    payload: {
      step: 421,
      type: "TRANSFER",
      amount: 490000.0,
      oldbalanceOrg: 500000.0,
      newbalanceOrig: 10000.0,
      oldbalanceDest: 0.0,
      newbalanceDest: 49000.0,
    },
    label: "Mule Account Funneling Transfer (₹4,90,000)",
  },
  {
    type: "msg",
    payload: {
      text: "Aapka order deliver ho gaya hai. Delivery partner ko 5 star rating dein. Dhanyawad!",
      language: "hinglish",
    },
    label: "Hinglish Order Delivery Confirmation",
  },
];

export function Dashboard() {
  const [liveSync, setLiveSync] = useState(true);
  const [isSimulating, setIsSimulating] = useState(false);
  const [simCount, setSimCount] = useState(0);
  const [lastStreamEvent, setLastStreamEvent] = useState<string | null>(null);
  const simIndexRef = useRef(0);
  const simIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const summaryAsync = useAsync<DashboardSummary>(
    async () => {
      const res = await fetch("/api/v1/dashboard/summary", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as DashboardSummary;
    },
    [],
    {
      pollIntervalMs: liveSync ? 3000 : undefined,
      listenToEvents: ["prediction-created"],
    }
  );

  const trendsAsync = useAsync<TrendsResponse>(
    async () => {
      const res = await fetch("/api/v1/dashboard/trends", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return (await res.json()) as TrendsResponse;
    },
    [],
    {
      pollIntervalMs: liveSync ? 6000 : undefined,
      listenToEvents: ["prediction-created"],
    }
  );

  // Manual refresh helper
  const handleManualRefresh = () => {
    summaryAsync.refetch(false);
    trendsAsync.refetch(false);
    toast.info("Dashboard refreshed", { description: "Loaded latest predictions from database." });
  };

  // Real-time stream simulator engine
  const startSimulation = useCallback(() => {
    if (simIntervalRef.current) return;
    setIsSimulating(true);
    toast.success("Real-Time Stream Simulation Started", {
      description: "Injecting live UPI transactions and multilingual messages every 3 seconds...",
    });

    const runSimStep = async () => {
      const item = SIMULATION_POOL[simIndexRef.current % SIMULATION_POOL.length];
      simIndexRef.current += 1;

      try {
        const endpoint = item.type === "tx" ? "/api/v1/transactions/analyze" : "/api/v1/messages/analyze";
        const res = await fetch(endpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(item.payload),
        });
        if (res.ok) {
          const data = await res.json();
          setSimCount((c) => c + 1);
          setLastStreamEvent(`${item.label} → ${data.risk_level || (data.prediction === 1 ? "FLAGGED" : "CLEARED")}`);
          if (typeof window !== "undefined") {
            window.dispatchEvent(new CustomEvent("prediction-created", { detail: data }));
          }
        }
      } catch (err) {
        console.error("Simulation ingest error:", err);
      }
    };

    // Run first step immediately, then on interval
    void runSimStep();
    simIntervalRef.current = setInterval(runSimStep, 3000);
  }, []);

  const stopSimulation = useCallback(() => {
    if (simIntervalRef.current) {
      clearInterval(simIntervalRef.current);
      simIntervalRef.current = null;
    }
    setIsSimulating(false);
    toast.info("Stream Simulation Paused");
  }, []);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (simIntervalRef.current) {
        clearInterval(simIntervalRef.current);
      }
    };
  }, []);

  const summary = summaryAsync.data;
  const trends = trendsAsync.data;

  // KPI values
  const kpis: Record<string, number | string> = summary
    ? {
        total: summary.total_predictions,
        fraud: summary.fraud_count,
        scam: summary.scam_count,
        high: summary.high_risk_count,
        drift: summary.drift_status_summary.drift_detected > 0
          ? `${summary.drift_status_summary.drift_detected} drift`
          : summary.drift_status_summary.watch > 0
            ? `${summary.drift_status_summary.watch} watch`
            : `${summary.drift_status_summary.no_drift} stable`,
      }
    : {};

  // Risk distribution (pie)
  const riskPie = summary
    ? [
        { name: "Low", value: summary.risk_distribution.low, color: "var(--accent)" },
        { name: "Medium", value: summary.risk_distribution.medium, color: "var(--chart-5)" },
        { name: "High", value: summary.risk_distribution.high, color: "var(--primary)" },
        { name: "Critical", value: summary.risk_distribution.critical, color: "var(--destructive)" },
      ]
    : [];

  // Language distribution (pie)
  const langPie =
    summary?.language_distribution.map((l, i) => ({
      name: l.language,
      value: l.count,
      color: ["var(--primary)", "var(--accent)", "var(--destructive)", "var(--chart-4)", "var(--chart-5)"][i % 5],
    })) ?? [];

  // Fraud-rate trend — prefer PaySim benchmark if Prisma is empty.
  const prismaTrend = trends?.prisma_trends ?? [];
  const paysim = trends?.paysim_benchmark ?? null;
  const usePaysim = prismaTrend.length === 0 && paysim !== null;
  const fraudRateData = usePaysim
    ? paysim!.timestamps.map((t, i) => ({
        label: String(t),
        value: paysim!.fraud_rate_trend[i] ?? 0,
      }))
    : prismaTrend.map((b) => ({
        label: b.bucket.slice(5, 16), // YYYY-MM-DDTHH -> MM-DD HH
        value: b.fraud_rate,
      }));

  return (
    <div className="space-y-6">
      {/* Top Header with Live Real-Time Controls */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-semibold text-foreground flex items-center gap-2">
            Dashboard
            {liveSync ? (
              <span className="flex items-center gap-1.5 rounded-full bg-accent/15 px-2.5 py-0.5 text-xs font-medium text-accent">
                <span className="size-2 animate-pulse rounded-full bg-accent" />
                Live Sync (3s)
              </span>
            ) : (
              <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
                Sync Paused
              </span>
            )}
          </h2>
          <p className="text-sm text-muted-foreground">
            Real-time KPIs and trends from live Prisma predictions + ML microservice inference.
          </p>
        </div>

        {/* Live Controls */}
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setLiveSync(!liveSync)}
            className="text-xs"
            title="Toggle automatic background polling"
          >
            <Radio className={cn("size-3.5 mr-1.5", liveSync ? "text-accent animate-pulse" : "text-muted-foreground")} />
            {liveSync ? "Auto-Refresh: ON" : "Auto-Refresh: OFF"}
          </Button>

          <Button
            variant="outline"
            size="sm"
            onClick={handleManualRefresh}
            disabled={summaryAsync.loading}
            className="text-xs"
            title="Refresh dashboard immediately"
          >
            <RefreshCw className={cn("size-3.5 mr-1.5", summaryAsync.loading && "animate-spin")} />
            Refresh
          </Button>

          {isSimulating ? (
            <Button
              variant="destructive"
              size="sm"
              onClick={stopSimulation}
              className="text-xs font-semibold shadow-sm"
            >
              <Square className="size-3.5 mr-1.5 fill-current" />
              Stop Stream ({simCount})
            </Button>
          ) : (
            <Button
              variant="default"
              size="sm"
              onClick={startSimulation}
              className="text-xs font-semibold bg-primary hover:bg-primary/90 text-primary-foreground shadow-sm"
            >
              <Play className="size-3.5 mr-1.5 fill-current" />
              Simulate Live Stream
            </Button>
          )}
        </div>
      </div>

      {/* Streaming Banner when Active */}
      {isSimulating && (
        <Card className="border-accent/40 bg-accent/10 animate-in fade-in duration-300">
          <CardContent className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between text-xs sm:text-sm">
            <div className="flex items-center gap-2 text-foreground font-medium">
              <Zap className="size-4 text-accent animate-bounce" />
              <span>Real-Time Ingestion Active: Streaming live transactions & multilingual messages...</span>
            </div>
            <div className="flex items-center gap-3">
              <Badge variant="outline" className="bg-background/80 font-mono text-xs">
                Injected: {simCount} events
              </Badge>
              {lastStreamEvent && (
                <span className="text-muted-foreground truncate max-w-xs text-xs font-mono">
                  {lastStreamEvent}
                </span>
              )}
            </div>
          </CardContent>
        </Card>
      )}

      {/* KPI row */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {KPI_CARDS.map((k) => {
          const Icon = k.icon;
          const value = kpis[k.id] ?? "—";
          return (
            <Card key={k.id} className="transition-all hover:border-primary/40">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between">
                  <CardDescription className="text-xs uppercase tracking-wider">
                    {k.label}
                  </CardDescription>
                  <Icon className={cn("size-4", k.color)} aria-hidden="true" />
                </div>
              </CardHeader>
              <CardContent>
                <div className={cn("text-2xl font-bold tabular-nums tracking-tight", k.color)}>
                  {value}
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {summaryAsync.error ? (
        <ErrorState
          message={`Failed to load dashboard summary: ${summaryAsync.error}`}
          onRetry={summaryAsync.refetch}
        />
      ) : null}

      {/* ML service status banner */}
      {summary && !summary.ml_service_online ? (
        <Card className="border-destructive/30 bg-destructive/5">
          <CardContent className="flex items-center gap-2 py-3 text-sm text-destructive">
            <AlertTriangle className="size-4" aria-hidden="true" />
            The Python ML service is currently unreachable. KPIs above come from
            the Prisma database; per-model metrics and dataset summary below may
            be unavailable until the service is back online.
          </CardContent>
        </Card>
      ) : null}

      {/* Charts row 1: risk distribution + language distribution */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center justify-between">
              <span>Risk distribution</span>
              <span className="text-xs font-normal text-muted-foreground">Live Prisma breakdown</span>
            </CardTitle>
            <CardDescription>
              Predictions grouped by risk level (Low, Medium, High, Critical).
            </CardDescription>
          </CardHeader>
          <CardContent>
            {summaryAsync.loading && !summary ? (
              <LoadingState rows={2} />
            ) : summary && (summary.risk_distribution.low + summary.risk_distribution.medium + summary.risk_distribution.high + summary.risk_distribution.critical) > 0 ? (
              <SimplePieChart data={riskPie} height={260} formatValue={fmtNumber} />
            ) : (
              <EmptyState />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base flex items-center justify-between">
              <span>Language distribution</span>
              <span className="text-xs font-normal text-muted-foreground">Scam message detection</span>
            </CardTitle>
            <CardDescription>
              Predictions grouped by detected language (English, Hindi, Hinglish).
            </CardDescription>
          </CardHeader>
          <CardContent>
            {summaryAsync.loading && !summary ? (
              <LoadingState rows={2} />
            ) : summary && summary.language_distribution.length > 0 ? (
              <SimplePieChart data={langPie} height={260} formatValue={fmtNumber} />
            ) : (
              <EmptyState message="No message predictions yet — analyze a message to populate." />
            )}
          </CardContent>
        </Card>
      </div>

      {/* Charts row 2: fraud rate trend */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">
            Fraud-rate trend {usePaysim ? "(PaySim benchmark)" : "(live session)"}
          </CardTitle>
          <CardDescription>
            {usePaysim
              ? "No live predictions yet — showing fraud rate per PaySim step-window (10-hour buckets) from the public mobile-money simulator training split."
              : trends && trends.bucket_mode === "day"
                ? "Per-day fraud rate for the last 7 days (per-hour buckets would be too sparse)."
                : "Per-hour fraud rate for the last 24 hours."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {trendsAsync.loading ? (
            <LoadingState rows={2} />
          ) : trendsAsync.error ? (
            <ErrorState
              message={`Failed to load trends: ${trendsAsync.error}`}
              onRetry={trendsAsync.refetch}
            />
          ) : fraudRateData.length > 0 ? (
            <SimpleLineChart
              data={fraudRateData}
              height={260}
              formatY={(n) => fmtPct(n, 0)}
              formatValue={(n) => fmtPct(n, 2)}
            />
          ) : (
            <EmptyState message="No trend data yet — make a prediction to start populating live trends." />
          )}
        </CardContent>
      </Card>

      {/* Charts row 3: model metrics F1 comparison */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Model F1 comparison</CardTitle>
          <CardDescription>
            Real F1 scores from the ML service metadata for each trained model.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {summaryAsync.loading ? (
            <LoadingState rows={2} />
          ) : summary && summary.model_metrics.length > 0 ? (
            <SimpleBarChart
              data={summary.model_metrics.map((m) => ({
                label: m.name,
                value: m.metrics.f1,
                color: m.active ? "var(--primary)" : "var(--muted-foreground)",
              }))}
              height={260}
              horizontal
              formatValue={(n) => fmtNumber(n, 4)}
            />
          ) : (
            <EmptyState message="Model metrics unavailable — is the ML service running?" />
          )}
        </CardContent>
      </Card>

      {/* Recent predictions */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Recent predictions</CardTitle>
          <CardDescription>
            Top 10 most recent predictions persisted in Prisma (SQLite).
          </CardDescription>
        </CardHeader>
        <CardContent>
          {summaryAsync.loading ? (
            <LoadingState rows={4} />
          ) : summary && summary.recent_predictions.length > 0 ? (
            <div className="max-h-96 overflow-y-auto scroll-area-thin">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="w-20">Type</TableHead>
                    <TableHead>Summary</TableHead>
                    <TableHead className="w-20">Label</TableHead>
                    <TableHead className="w-20">Risk</TableHead>
                    <TableHead className="w-32 text-right">Score</TableHead>
                    <TableHead className="w-32 text-right">When</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {summary.recent_predictions.slice(0, 10).map((p) => (
                    <TableRow key={p.id}>
                      <TableCell>
                        <Badge variant="outline" className="text-xs">
                          {p.input_type === "transaction" ? "TX" : "MSG"}
                        </Badge>
                      </TableCell>
                      <TableCell className="max-w-[280px] truncate text-xs text-muted-foreground">
                        {p.input_summary}
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant={p.predicted_label === 1 ? "destructive" : "secondary"}
                          className="text-xs"
                        >
                          {p.predicted_label === 1 ? "Fraud/Scam" : "Legit"}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <Badge variant="outline" className={cn("text-xs", riskClass(p.risk_level))}>
                          {p.risk_level}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-right tabular-nums text-xs">
                        {fmtNumber(p.risk_score)}
                      </TableCell>
                      <TableCell className="text-right text-xs text-muted-foreground">
                        {fmtDate(p.created_at)}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          ) : (
            <EmptyState />
          )}
        </CardContent>
      </Card>

      <Disclaimer />
    </div>
  );
}

export default Dashboard;
