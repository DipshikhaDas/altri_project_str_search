"use server";

import { revalidatePath } from "next/cache";
import { postFeedback, postSignals } from "@/lib/api";

export async function submitFeedback(input: {
  clientId: string;
  dealId: string;
  reaction: "up" | "down";
  comment: string;
}): Promise<{ error?: string }> {
  let result: Awaited<ReturnType<typeof postFeedback>>;
  try {
    result = await postFeedback({
      client_id: input.clientId,
      deal_id: input.dealId,
      reaction: input.reaction,
      comment: input.comment,
    });
  } catch {
    return { error: "Could not reach the server" };
  }
  if (!result.ok) {
    return { error: result.error };
  }
  revalidatePath(`/clients/${input.clientId}`);
  return {};
}

export async function generateSignals(clientId: string): Promise<{ error?: string }> {
  let ok = false;
  try {
    ok = await postSignals(clientId);
  } catch {
    ok = false;
  }
  if (!ok) {
    return { error: "Something went wrong" };
  }
  revalidatePath(`/clients/${clientId}`);
  return {};
}
