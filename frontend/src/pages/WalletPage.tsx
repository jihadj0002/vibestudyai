import { CreditCard, RefreshCw, Wallet } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";
import {
  fetchCreditTransactions,
  fetchPlans,
  fetchUsageRecords,
  fetchWallet,
  switchPlan,
  type CreditTransactionData,
  type PlanData,
  type UsageRecordData,
  type WalletData,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatBdt, formatCredits, formatDateTime, formatUsd } from "@/lib/billing";
import { cn } from "@/lib/utils";

function Stat({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-md border border-border bg-background p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 text-xl font-semibold tabular-nums">{value}</p>
      {hint && <p className="mt-1 text-[11px] text-muted-foreground">{hint}</p>}
    </div>
  );
}

export function WalletPage() {
  const { t } = useI18n();
  const { user, loading: authLoading } = useAuth();
  const [wallet, setWallet] = useState<WalletData | null>(null);
  const [plans, setPlans] = useState<PlanData[]>([]);
  const [usage, setUsage] = useState<UsageRecordData[]>([]);
  const [transactions, setTransactions] = useState<CreditTransactionData[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [switching, setSwitching] = useState<string | null>(null);

  const loadActivity = useCallback(async () => {
    const [usageData, transactionData] = await Promise.all([
      fetchUsageRecords(),
      fetchCreditTransactions(),
    ]);
    setUsage(usageData);
    setTransactions(transactionData);
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [walletData, planData] = await Promise.all([
        fetchWallet(),
        fetchPlans(),
        loadActivity(),
      ]);
      setWallet(walletData);
      setPlans(planData);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.wallet.loadError);
    } finally {
      setLoading(false);
    }
  }, [loadActivity, t.wallet.loadError]);

  useEffect(() => {
    if (user) void loadAll();
  }, [user, loadAll]);

  if (authLoading || loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-sm text-muted-foreground">{t.wallet.loading}</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (!wallet) {
    return (
      <div className="mx-auto max-w-5xl space-y-4">
        <h1 className="text-2xl font-semibold tracking-tight md:text-3xl">{t.wallet.title}</h1>
        <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error || t.wallet.loadError}
        </p>
        <Button variant="outline" onClick={() => void loadAll()}>
          <RefreshCw className="h-4 w-4" />
          {t.wallet.retry}
        </Button>
      </div>
    );
  }

  const currentPlan = wallet.subscription.plan;
  const handleSwitch = async (plan: PlanData) => {
    if (plan.code === currentPlan.code || switching) return;
    if (!window.confirm(`${t.wallet.switchConfirm} (${plan.name})`)) return;
    setSwitching(plan.code);
    setError("");
    try {
      const updated = await switchPlan(plan.code);
      setWallet(updated);
      await loadActivity();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.wallet.loadError);
    } finally {
      setSwitching(null);
    }
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight md:text-3xl">
            <Wallet className="h-6 w-6 text-primary" />
            {t.wallet.title}
          </h1>
          <p className="text-sm text-muted-foreground md:text-base">{t.wallet.subtitle}</p>
        </div>
        <Button variant="outline" size="sm" onClick={() => void loadAll()}>
          <RefreshCw className="h-3.5 w-3.5" />
          {t.wallet.retry}
        </Button>
      </div>

      {error && (
        <p className="rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>{t.wallet.available}</CardTitle>
            <CardDescription>
              {t.wallet.updated}: {formatDateTime(wallet.updated_at)}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 sm:grid-cols-3">
              <Stat
                label={t.wallet.total}
                value={formatCredits(wallet.total_available)}
                hint={`${t.wallet.reservedFree}: ${formatCredits(wallet.reserved_free)} · ${t.wallet.reservedPaid}: ${formatCredits(wallet.reserved_paid)}`}
              />
              <Stat
                label={t.wallet.freeCredits}
                value={formatCredits(wallet.available_free)}
                hint={`${t.wallet.freeCredits}: ${formatCredits(wallet.free_credits)}`}
              />
              <Stat
                label={t.wallet.paidCredits}
                value={formatCredits(wallet.available_paid)}
                hint={`${t.wallet.paidCredits}: ${formatCredits(wallet.paid_credits)}`}
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CreditCard className="h-4 w-4 text-primary" />
              {t.wallet.plan}
            </CardTitle>
            <CardDescription>{currentPlan.name}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">{t.wallet.monthlyCredits}</span>
              <span className="font-medium">{formatCredits(currentPlan.monthly_credits, 0)}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">{t.wallet.maxPower}</span>
              <span className="font-medium capitalize">{currentPlan.max_power}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">{t.wallet.price}</span>
              <span className="font-medium">{formatBdt(currentPlan.price_bdt)}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">{t.wallet.renews}</span>
              <span className="font-medium">{formatDateTime(wallet.subscription.current_period_end)}</span>
            </div>
            <div className="mt-3 space-y-1 border-t border-border pt-3 text-xs text-muted-foreground">
              <p className="font-medium text-foreground">{t.wallet.pricing}</p>
              <p>
                {t.wallet.usdRate}: {wallet.pricing.usd_to_bdt_rate}
              </p>
              <p>
                {t.wallet.serviceFee}: {wallet.pricing.service_fee_percent}%
              </p>
              <p>
                {t.wallet.embeddingModel}: {wallet.pricing.embedding_model || "—"}
              </p>
            </div>
          </CardContent>
        </Card>
      </div>

      <section className="space-y-3">
        <h2 className="text-lg font-semibold">{t.wallet.plans}</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {plans.map((plan) => {
            const active = plan.code === currentPlan.code;
            return (
              <Card key={plan.id} className={cn(active && "border-primary/50 ring-1 ring-primary/20")}>
                <CardHeader>
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle>{plan.name}</CardTitle>
                    {active && (
                      <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[11px] font-medium text-primary">
                        {t.wallet.currentPlan}
                      </span>
                    )}
                  </div>
                  <CardDescription className="text-base font-semibold text-foreground">
                    {formatBdt(plan.price_bdt)}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <div className="flex justify-between gap-3">
                    <span className="text-muted-foreground">{t.wallet.monthlyCredits}</span>
                    <span className="font-medium">{formatCredits(plan.monthly_credits, 0)}</span>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-muted-foreground">{t.wallet.maxPower}</span>
                    <span className="font-medium capitalize">{plan.max_power}</span>
                  </div>
                  {plan.features?.length > 0 && (
                    <ul className="list-inside list-disc space-y-1 text-xs text-muted-foreground">
                      {plan.features.map((feature) => (
                        <li key={feature}>{feature}</li>
                      ))}
                    </ul>
                  )}
                  <Button
                    className="w-full"
                    variant={active ? "outline" : "default"}
                    disabled={active || switching !== null}
                    onClick={() => void handleSwitch(plan)}
                  >
                    {switching === plan.code ? t.wallet.switching : active ? t.wallet.currentPlan : t.wallet.switchPlan}
                  </Button>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </section>

      <Card>
        <CardHeader>
          <CardTitle>{t.wallet.usage}</CardTitle>
        </CardHeader>
        <CardContent>
          {usage.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t.wallet.noUsage}</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left text-xs">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-3 font-medium">{t.wallet.date}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.task}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.model}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.tokens}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.credits}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.cost}</th>
                    <th className="py-2 font-medium">{t.wallet.status}</th>
                  </tr>
                </thead>
                <tbody>
                  {usage.map((item) => (
                    <tr key={item.id} className="border-b border-border/60 last:border-0">
                      <td className="py-2 pr-3 whitespace-nowrap text-muted-foreground">
                        {formatDateTime(item.created_at)}
                      </td>
                      <td className="py-2 pr-3 capitalize">{item.task}</td>
                      <td className="py-2 pr-3">
                        <span className="font-medium">{item.model_id || "—"}</span>
                        <span className="block text-muted-foreground">{item.provider || "—"}</span>
                      </td>
                      <td className="py-2 pr-3 tabular-nums">
                        {item.prompt_tokens + item.completion_tokens}
                        <span className="block text-muted-foreground">
                          {item.prompt_tokens} + {item.completion_tokens}
                          {item.embedding_tokens > 0 ? ` · e${item.embedding_tokens}` : ""}
                        </span>
                      </td>
                      <td className="py-2 pr-3 tabular-nums">{formatCredits(item.credits, 4)}</td>
                      <td className="py-2 pr-3 tabular-nums">{formatUsd(item.cost_usd)}</td>
                      <td className="py-2">
                        <span className="rounded-full bg-muted px-2 py-0.5 capitalize">{item.status}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>{t.wallet.transactions}</CardTitle>
        </CardHeader>
        <CardContent>
          {transactions.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t.wallet.noTransactions}</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-3 font-medium">{t.wallet.date}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.kind}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.pool}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.amount}</th>
                    <th className="py-2 pr-3 font-medium">{t.wallet.balances}</th>
                    <th className="py-2 font-medium">{t.wallet.description}</th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.map((item) => {
                    const amount = Number(item.amount);
                    return (
                      <tr key={item.id} className="border-b border-border/60 last:border-0">
                        <td className="py-2 pr-3 whitespace-nowrap text-muted-foreground">
                          {formatDateTime(item.created_at)}
                        </td>
                        <td className="py-2 pr-3 capitalize">{item.kind.replaceAll("_", " ")}</td>
                        <td className="py-2 pr-3 capitalize">{item.pool}</td>
                        <td
                          className={cn(
                            "py-2 pr-3 tabular-nums font-medium",
                            amount < 0 ? "text-destructive" : "text-emerald-600 dark:text-emerald-400",
                          )}
                        >
                          {amount > 0 ? "+" : ""}
                          {formatCredits(item.amount, 4)}
                        </td>
                        <td className="py-2 pr-3 tabular-nums text-muted-foreground">
                          {formatCredits(item.balance_free_after)} / {formatCredits(item.balance_paid_after)}
                        </td>
                        <td className="py-2 pr-3 text-muted-foreground">
                          {item.description || item.reference || "—"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
