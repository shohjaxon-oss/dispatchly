import type { EquipmentType, FieldConfidence, SourceSpan } from './types';
import { calculateProfit } from './calculator';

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

// US States abbreviation dictionary
const US_STATES: Record<string, string> = {
  AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California',
  CO: 'Colorado', CT: 'Connecticut', DE: 'Delaware', FL: 'Florida', GA: 'Georgia',
  HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa',
  KS: 'Kansas', KY: 'Kentucky', LA: 'Louisiana', ME: 'Maine', MD: 'Maryland',
  MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota', MS: 'Mississippi', MO: 'Missouri',
  MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire', NJ: 'New Jersey',
  NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota', OH: 'Ohio',
  OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina',
  SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont',
  VA: 'Virginia', WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming',
};

// Known approximate mileages for common freight routes
const ROUTE_DISTANCES: Record<string, number> = {
  'Chicago, IL->Dallas, TX': 920,
  'Joliet, IL->Dallas, TX': 905,
  'Atlanta, GA->Miami, FL': 660,
  'Los Angeles, CA->Phoenix, AZ': 372,
  'Philadelphia, PA->Columbus, OH': 475,
  'Charlotte, NC->Newark, NJ': 590,
  'Kansas City, MO->Memphis, TN': 455,
  'Dallas, TX->Chicago, IL': 920,
  'Miami, FL->Atlanta, GA': 660,
};

export function parseFreightMessage(rawText: string, carrierName: string = 'Silk Road Freight', carrierMc: string = '1192834'): ExtractedLoadResult {
  const text = rawText.trim();
  const spans: SourceSpan[] = [];

  // Default values
  let origin_city = 'Chicago';
  let origin_state = 'IL';
  let destination_city = 'Dallas';
  let destination_state = 'TX';
  let pickup_window = 'Tomorrow 08:00 AM';
  let delivery_window = 'Next Day 02:00 PM';
  let equipment: EquipmentType = 'dry_van';
  let weight_lb: number | null = 38000;
  let miles: number | null = 920;
  let rate_usd: number | null = 2450;
  const commodity = 'General Freight (Palletized)';
  let broker_name = 'TQL';
  let broker_mc = 'MC-248762';

  const confScores: FieldConfidence = {
    origin: 0.95,
    destination: 0.95,
    pickup: 0.85,
    delivery: 0.85,
    equipment: 0.92,
    weight_lb: 0.88,
    rate_usd: 0.94,
    overall: 0.91,
  };

  // 1. Origin & Destination matching
  // Look for patterns like "Chicago, IL to Dallas, TX", "Pickup: Atlanta GA", "Origin: Joliet, IL -> Dest: Dallas, TX"
  const laneRegex = /(?:from|origin|pickup|pu)?[:\s]*([A-Za-z\s]+)[,\s]+([A-Z]{2})\s*(?:to|->|-->|dest|del|delivery|drop)[:\s]*([A-Za-z\s]+)[,\s]+([A-Z]{2})/i;
  const laneMatch = text.match(laneRegex);

  if (laneMatch) {
    const origC = laneMatch[1].trim();
    const origS = laneMatch[2].toUpperCase().trim();
    const destC = laneMatch[3].trim();
    const destS = laneMatch[4].toUpperCase().trim();

    if (US_STATES[origS] && origC.length > 2) {
      origin_city = origC;
      origin_state = origS;
      confScores.origin = 0.96;
      spans.push({ field: 'origin', start: laneMatch.index || 0, end: (laneMatch.index || 0) + origC.length + 4, snippet: `${origC}, ${origS}` });
    }
    if (US_STATES[destS] && destC.length > 2) {
      destination_city = destC;
      destination_state = destS;
      confScores.destination = 0.96;
      spans.push({ field: 'destination', start: (laneMatch.index || 0) + 15, end: (laneMatch.index || 0) + 35, snippet: `${destC}, ${destS}` });
    }
  }

  // Route miles lookup
  const routeKey = `${origin_city}, ${origin_state}->${destination_city}, ${destination_state}`;
  if (ROUTE_DISTANCES[routeKey]) {
    miles = ROUTE_DISTANCES[routeKey];
  } else {
    // Miles regex check
    const milesMatch = text.match(/(\d{2,4})\s*(?:mi|miles|loaded miles)/i);
    if (milesMatch) {
      miles = parseInt(milesMatch[1], 10);
    } else {
      miles = 750;
    }
  }

  // 2. Equipment type
  if (/reefer|chilled|frozen|temp control/i.test(text)) {
    equipment = 'reefer';
    confScores.equipment = 0.95;
    spans.push({ field: 'equipment', start: 0, end: 10, snippet: 'Reefer' });
  } else if (/flatbed|tarp|straps/i.test(text)) {
    equipment = 'flatbed';
    confScores.equipment = 0.95;
  } else if (/power only|po\b/i.test(text)) {
    equipment = 'power_only';
    confScores.equipment = 0.90;
  } else if (/step deck|stepdeck/i.test(text)) {
    equipment = 'step_deck';
    confScores.equipment = 0.92;
  } else if (/van|dry van|53v|53'|dry/i.test(text)) {
    equipment = 'dry_van';
    confScores.equipment = 0.96;
  }

  // 3. Rate USD
  const rateMatch = text.match(/\$\s*(\d{1,2}(?:,\d{3})*|\d{3,5})(?:\s*flat|\s*all[- ]in|\s*total)?/i) ||
                    text.match(/(?:rate|pay|paying|offer|gross)[:\s]*\$?\s*(\d{1,2}(?:,\d{3})*|\d{3,5})/i);
  if (rateMatch) {
    const rawNum = rateMatch[1].replace(/,/g, '');
    const num = parseInt(rawNum, 10);
    if (num > 200 && num < 25000) {
      rate_usd = num;
      confScores.rate_usd = 0.98;
      spans.push({ field: 'rate_usd', start: rateMatch.index || 0, end: (rateMatch.index || 0) + rateMatch[0].length, snippet: rateMatch[0] });
    }
  } else {
    confScores.rate_usd = 0.65;
  }

  // 4. Weight in lbs
  const weightMatch = text.match(/(\d{1,2}(?:,\d{3})*|\d{2,5})\s*(?:lbs|lb|pounds|k\s*lbs)/i);
  if (weightMatch) {
    const wNum = parseInt(weightMatch[1].replace(/,/g, ''), 10);
    if (wNum > 1000 && wNum < 55000) {
      weight_lb = wNum;
      confScores.weight_lb = 0.94;
    }
  }

  // 5. Broker identity
  if (/tql|total quality/i.test(text)) {
    broker_name = 'TQL';
    broker_mc = 'MC-248762';
  } else if (/c\.?h\.?\s*robinson/i.test(text)) {
    broker_name = 'C.H. Robinson';
    broker_mc = 'MC-107012';
  } else if (/echo/i.test(text)) {
    broker_name = 'Echo Global Logistics';
    broker_mc = 'MC-510006';
  } else if (/coyote/i.test(text)) {
    broker_name = 'Coyote Logistics';
    broker_mc = 'MC-561391';
  } else {
    const mcMatch = text.match(/MC[- #]*(\d{5,7})/i);
    if (mcMatch) {
      broker_mc = `MC-${mcMatch[1]}`;
      broker_name = `Broker ${broker_mc}`;
    }
  }

  // 6. Dates
  const pickupMatch = text.match(/(?:pick(?:up)?|pu)[:\s]*([A-Za-z0-9/\s:-]+?(?=(?:del|drop|to|\n|$)))/i);
  if (pickupMatch && pickupMatch[1].trim().length > 3) {
    pickup_window = pickupMatch[1].trim();
    confScores.pickup = 0.90;
  }

  const delivMatch = text.match(/(?:del(?:ivery)?|drop)[:\s]*([A-Za-z0-9/\s:-]+?(?=(?:rate|weight|van|\n|$)))/i);
  if (delivMatch && delivMatch[1].trim().length > 3) {
    delivery_window = delivMatch[1].trim();
    confScores.delivery = 0.90;
  }

  // Calculate overall confidence
  const overall = (
    confScores.origin * 0.2 +
    confScores.destination * 0.2 +
    confScores.rate_usd * 0.2 +
    confScores.equipment * 0.15 +
    confScores.pickup * 0.15 +
    confScores.weight_lb * 0.1
  );
  confScores.overall = parseFloat(overall.toFixed(2));

  const needs_review = overall < 0.80 || !rate_usd || !miles;

  // Compute recommended counter offer
  const profit = calculateProfit({ miles, rate_usd, origin_state, destination_state });
  const targetCounter = profit.recommendedCounterOffer;

  // Generate three contextual English draft replies for US Freight Brokers
  const draft_reply_en = `Hi Team,\n\nWe have a 53' ${equipment.replace('_', ' ')} available in ${origin_city}, ${origin_state} ready to cover this lane to ${destination_city}, ${destination_state}.\n\nOur unit is clean, air-ride with tracking. We can do this at $${targetCounter} all-in.\n\nPlease let us know if we can lock this in. MC# ${carrierMc} (${carrierName}).\n\nThanks,\nDispatch Operations`;

  const counter_reply_en = `Good day,\n\nRegarding the ${origin_city}, ${origin_state} to ${destination_city}, ${destination_state} load ($${rate_usd}):\nWe have an empty truck right nearby with 2 hours notice. Given current market fuel and lane demand, can you meet us at $${targetCounter}?\n\nIf that works, please send the rate confirmation to dispatch@${carrierName.toLowerCase().replace(/\s+/g, '')}.com (MC# ${carrierMc}).\n\nBest regards,`;

  const accept_reply_en = `Hi,\n\nWe accept the load from ${origin_city}, ${origin_state} to ${destination_city}, ${destination_state} at $${rate_usd} all-in.\n\nPlease assign to MC# ${carrierMc} (${carrierName}) and email the Rate Confirmation over right away. Driver info will follow upon ratecon sign.\n\nThank you!`;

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
    commodity,
    broker_name,
    broker_mc,
    confidence: confScores.overall,
    confidence_scores: confScores,
    source_spans: spans,
    needs_review,
    draft_reply_en,
    counter_reply_en,
    accept_reply_en,
  };
}
