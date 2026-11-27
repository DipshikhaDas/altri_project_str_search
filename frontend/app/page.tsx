import Link from "next/link";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { getClients, type ClientSummary } from "@/lib/api";
import { formatMoney, humanize } from "@/lib/format";

export const dynamic = "force-dynamic";

function formatBudget(client: ClientSummary): string {
  return `${formatMoney(client.budget)} (${client.budget_flexibility})`;
}

export default async function Home() {
  const clients = await getClients();

  return (
    <main className="mx-auto w-full max-w-6xl p-6">
      <h1 className="mb-6 text-2xl font-semibold">Clients</h1>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>ID</TableHead>
            <TableHead>Name</TableHead>
            <TableHead>Focus</TableHead>
            <TableHead>Budget</TableHead>
            <TableHead>Top markets</TableHead>
            <TableHead className="text-right">Feedback</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {clients.map((client) => (
            <TableRow key={client.id}>
              <TableCell className="font-mono text-muted-foreground">{client.id}</TableCell>
              <TableCell>
                <Link href={`/clients/${client.id}`} className="font-medium underline-offset-4 hover:underline">
                  {client.name}
                </Link>
              </TableCell>
              <TableCell>{humanize(client.main_focus)}</TableCell>
              <TableCell>{formatBudget(client)}</TableCell>
              <TableCell>{client.top_markets.join(", ")}</TableCell>
              <TableCell className="text-right">{client.feedback_count}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </main>
  );
}
