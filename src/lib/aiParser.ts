import type { EquipmentType, FieldConfidence, SourceSpan } from './types';

export interface ExtractedLoadResult {
  origin_city: string;
  origin_state: string;
  destination_city: string;
  destination_state: string;
  pickup_window: string;
  delivery_window: string;
  equipment: EquipmentType;
  weight_lb: number | null;
  miles: number | null;
  rate_usd: number | null;
  commodity: string;
  broker_name: string;
  broker_mc: string;
  confidence: number;
  confidence_scores: FieldConfidence;
  source_spans: SourceSpan[];
  needs_review: boolean;
  draft_reply_en: string;
  counter_reply_en: string;
  accept_reply_en: string;
}

const US_STATES = new Set([
  'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE', 'FL', 'GA',
  'HI', 'ID', 'IL', 'IN', 'IA', 'KS', 'KY', 'LA', 'ME', 'MD',
  'MA', 'MI', 'MN', 'MS', 'MO', 'MT', 'NE', 'NV', 'NH', 'NJ',
  'NM', 'NY', 'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
  'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV', 'WI', 'WY',
]);

/**
 * Minimal client-side pattern helper without fabricated defaults.
 * Real LLM structured extraction with eval harness arrives in Step 05.
 * Any unextracted field remains empty/null with 0 confidence and needs_review=true.
 */
export function parseFreightMessage(rawText: string): ExtractedLoadResult {
  const text = rawText.trim();
  const spans: SourceSpan[] = [];

  let origin_city = '';
  let origin_state = '';
  let destination_city = '';
  let destination_state = '';
  let pickup_window = '';
  let delivery_window = '';
  let equipment: EquipmentType = 'other';
  let weight_lb: number | null = null;
  let miles: number | null = null;
  let rate_usd: number | null = null;
  let broker_name = '';
  let broker_mc = '';

  const confScores: FieldConfidence = {
    origin: 0,
    destination: 0,
    pickup: 0,
    delivery: 0,
    equipment: 0,
    weight_lb: 0,
    rate_usd: 0,
    overall: 0,
  };

  const laneRegex =
    /(?:from|origin|pickup|pu)?[:\s]*([A-Za-z.\s]+)[,\s]+([A-Z]{2})\s*(?:to|->|-->|dest|del|delivery|drop)[:\s]*([A-Za-z.\s]+)[,\s]+([A-Z]{2})/i;
  const laneMatch = text.match(laneRegex);

  if (laneMatch) {
    const origC = laneMatch[1].trim();
    const origS = laneMatch[2].toUpperCase().trim();
    const destC = laneMatch[3].trim();
    const destS = laneMatch[4].toUpperCase().trim();

    if (US_STATES.has(origS) && origC.length > 1) {
      origin_city = origC;
      origin_state = origS;
      confScores.origin = 0.5;
      spans.push({
        field: 'origin',
        start: laneMatch.index ?? 0,
        end: (laneMatch.index ?? 0) + origC.length + 4,
        snippet: `${origC}, ${origS}`,
      });
    }
    if (US_STATES.has(destS) && destC.length > 1) {
      destination_city = destC;
      destination_state = destS;
      confScores.destination = 0.5;
      spans.push({
        field: 'destination',
        start: laneMatch.index ?? 0,
        end: (laneMatch.index ?? 0) + laneMatch[0].length,
        snippet: `${destC}, ${destS}`,
      });
    }
  }

  const milesMatch = text.match(/(\d{2,4})\s*(?:mi|miles|loaded miles)\b/i);
  if (milesMatch) {
    miles = parseInt(milesMatch[1], 10);
  }

  if (/reefer|chilled|frozen|temp control/i.test(text)) {
    equipment = 'reefer';
    confScores.equipment = 0.5;
  } else if (/flatbed|tarp|straps/i.test(text)) {
    equipment = 'flatbed';
    confScores.equipment = 0.5;
  } else if (/power only|\bpo\b/i.test(text)) {
    equipment = 'power_only';
    confScores.equipment = 0.5;
  } else if (/step deck|stepdeck/i.test(text)) {
    equipment = 'step_deck';
    confScores.equipment = 0.5;
  } else if (/dry van|53v|53'|van/i.test(text)) {
    equipment = 'dry_van';
    confScores.equipment = 0.5;
  }

  const rateMatch =
    text.match(/\$\s*(\d{1,2}(?:,\d{3})*|\d{3,5})(?:\s*flat|\s*all[- ]in|\s*total)?/i) ||
    text.match(/(?:rate|pay|paying|offer|gross)[:\s]*\$?\s*(\d{1,2}(?:,\d{3})*|\d{3,5})/i);
  if (rateMatch) {
    const num = parseInt(rateMatch[1].replace(/,/g, ''), 10);
    if (num > 0 && num < 50000) {
      rate_usd = num;
      confScores.rate_usd = 0.5;
      spans.push({
        field: 'rate_usd',
        start: rateMatch.index ?? 0,
        end: (rateMatch.index ?? 0) + rateMatch[0].length,
        snippet: rateMatch[0],
      });
    }
  }

  const weightMatch = text.match(/(\d{1,2}(?:,\d{3})*|\d{2,5})\s*(?:lbs|lb|pounds)\b/i);
  if (weightMatch) {
    const wNum = parseInt(weightMatch[1].replace(/,/g, ''), 10);
    if (wNum > 0 && wNum < 80000) {
      weight_lb = wNum;
      confScores.weight_lb = 0.5;
    }
  }

  const mcMatch = text.match(/MC[- #]*(\d{5,7})/i);
  if (mcMatch) {
    broker_mc = `MC-${mcMatch[1]}`;
    broker_name = `Broker ${broker_mc}`;
  }

  const pickupMatch = text.match(/(?:pick(?:up)?|pu)[:\s]*([A-Za-z0-9/\s:-]+?(?=(?:del|drop|to|\n|$)))/i);
  if (pickupMatch && pickupMatch[1].trim().length > 3) {
    pickup_window = pickupMatch[1].trim();
    confScores.pickup = 0.5;
  }

  const delivMatch = text.match(/(?:del(?:ivery)?|drop)[:\s]*([A-Za-z0-9/\s:-]+?(?=(?:rate|weight|van|\n|$)))/i);
  if (delivMatch && delivMatch[1].trim().length > 3) {
    delivery_window = delivMatch[1].trim();
    confScores.delivery = 0.5;
  }

  const overall = parseFloat(
    (
      (confScores.origin +
        confScores.destination +
        confScores.rate_usd +
        confScores.equipment +
        confScores.pickup +
        confScores.weight_lb) /
      6
    ).toFixed(2),
  );
  confScores.overall = overall;

  return {
    origin_city,
    origin_state,
    destination_city,
    destination_state,
    pickup_window,
    delivery_window,
    equipment,
    weight_lb,
    miles,
    rate_usd,
    commodity: '',
    broker_name,
    broker_mc,
    confidence: overall,
    confidence_scores: confScores,
    source_spans: spans,
    needs_review: true,
    draft_reply_en: '',
    counter_reply_en: '',
    accept_reply_en: '',
  };
}
