export type SourcingOpportunity = {
  priorOfferMade?: boolean | null;
  reviewGuardHash?: string | null;
  reviewEvidenceLoaded?: boolean;
  evaluationId?: unknown;
  latestReview?: {pairVerdict:string|null;feedback:Record<string,unknown>|null;actionId:string|null;createdAt:string|null;corrections?:unknown[]} | null;
  opportunityId: string;
  candidateId?: string | null;
  runId: string;
  asin: string;
  amazonTitle: string;
  amazonImageUrl: string | null;
  sellerSku: string | null;
  sourceMode: string | null;
  sourceTags?: string[];
  amazonUrl: string;
  ebayItemId: string | null;
  ebayLegacyItemId: string | null;
  ebayUrl: string | null;
  ebayTitle: string;
  ebayImageUrl: string | null;
  sellerUsername: string | null;
  itemLocationCountry: string | null;
  conditionName: string | null;
  buyingOptions: string[];
  itemPrice: number | null;
  shippingPrice: number | null;
  landedCost: number | null;
  originalCurrency: string | null;
  originalItemPrice: number | null;
  originalShippingPrice: number | null;
  shippingQuoteStatus: "known_paid" | "known_free" | "unknown_no_cost" | "unknown_no_options";
  shippingQuoteLabel: string;
  quantityAvailable: number | null;
  auctionEndAt: string | null;
  bidCount: number | null;
  bestOfferEnabled: boolean;
  targetSalePrice: number | null;
  lastSalePrice: number | null;
  keepaAvg90Price: number | null;
  keepaAvg90Label: string | null;
  keepaCurrentPrice: number | null;
  keepaCurrentPriceLabel: string | null;
  keepaCurrentPriceSource: "buy_box" | "fba" | "mf" | "new" | "used_only" | "no_data" | null;
  keepaCurrentPriceFulfillment: "fba" | "mf" | null;
  keepaCurrentPriceIsBuyBox: boolean;
  myPrice: number | null;
  myQuantity: number;
  myPipelineQuantity: number;
  myPurchasedQuantity: number;
  myReceivedQuantity: number;
  myOutboundQuantity: number;
  myPriceFulfillment: "fba" | "mf" | null;
  currentInventoryUnits: number | null;
  monthlyVelocity: number | null;
  monthsOfSupply: number | null;
  inventoryNeedLevel: string | null;
  lastSoldAt: string | null;
  unitsSold90d: number;
  unitsSold120d: number;
  unitsSold365d: number;
  salesCountSource: "amazon_orders" | null;
  salesVelocitySuppression: {
    velocityAtDismissal: number | null;
    currentVelocity: number | null;
    requiredVelocity: number | null;
    metricWindowDays: number | null;
    lastEvaluatedAt: string | null;
    reactivatedAt: string | null;
    releaseEligible: boolean;
  } | null;
  opportunityType: string | null;
  status: string | null;
  estimatedProfit: number | null;
  estimatedRoiPercent: number | null;
  maxProfitableLandedCost: number | null;
  suggestedOfferPrice: number | null;
  requiredOfferPercentOfAsk: number | null;
  suggestedMaxBid: number | null;
  quantityMultiplier: number | null;
  totalProfitOpportunity: number | null;
  score: number | null;
  aiFlags: string[];
  matchingDiagnostics: unknown;
  diagnosticComparison?: DiagnosticComparison | null;
  exclusionReason?: ExclusionReason | null;
  decisionTrace?: DecisionTraceRow[];
  nearMissRank?: number | null;
  createdAt: string | null;
  listingStatus?: string | null;
  firstPresentedAt?: string | null;
  lastPresentedAt?: string | null;
  originatingRunId?: string | null;
  latestPresentedRunId?: string | null;
  originatingCycleId?: string | null;
  latestPresentedCycleId?: string | null;
  isNewThisRun?: boolean;
  presentationCount?: number;
};

export type ExclusionReason = {
  code: string;
  label: string;
  summary: string;
  source: string;
  eligible?: boolean;
  severity:
    | "hard_block"
    | "probable_non_match"
    | "review_threshold"
    | "score_threshold"
    | "profitability"
    | "availability"
    | "seller_rule"
    | "duplicate_history"
    | "unsupported_platform"
    | "item_location"
    | "other_eligibility_gate";
  category: string;
  diagnosticKeys: string[];
  finalRecommendation: string | null;
  finalStatus: string | null;
  secondaryReasons: Array<{
    code: string;
    label: string;
    summary: string;
    source: string;
    severity: ExclusionReason["severity"];
    category: string;
    diagnosticKeys: string[];
  }>;
  supportingSignals: string[];
};

export type DecisionTraceRow = {
  stage: string;
  diagnosticKey: string;
  result: "pass" | "fail" | "warning" | "unknown" | string;
  summary: string;
  reasonCode?: string;
};

export type DiagnosticComparison = {
  tokenHandling?: { ignored: string[]; unclassified: string[]; assigned: string[] };
  version: string;
  productIdentityVerdict?: string;
  businessEligibility?: string;
  businessReason?: string | null;
  evaluation?: Record<string, unknown>;
  recommendation: string | null;
  hardBlocks: string[];
  warnings: string[];
  evidenceSummary: string | null;
  rows: Array<{
    key: string;
    label: string;
    amazon: string | null;
    ebay: string | null;
    evidence: string | null;
    kind?: "identity" | "evidence" | "context";
    ruleFamily?: string;
    evidenceSource?: string;
    comparisonResult?: "match" | "conflict" | "review" | "unknown";
    comparisonReason?: string;
    amazonEvidence?: Record<string, unknown>;
    ebayEvidence?: Record<string, unknown>;
  }>;
};

export type SourcingSettings = {
  setting_id?: string;
  min_amazon_price: number;
  min_roi_percent: number;
  min_profit_dollars: number;
  sales_lookback_days: number;
  inventory_need_months_threshold: number;
  buyer_zip: string;
  buyer_country: string;
  item_location_countries: string[];
  delivery_country: string;
  best_offer_min_ask_percent: number;
  excluded_keywords: string[];
};

export type SourcingRun = {
  sourcing_run_id: string;
  run_type: string;
  status: string;
  started_at: string | null;
  completed_at: string | null;
  seed_asin_count: number | null;
  ebay_candidate_count: number | null;
  opportunity_count: number | null;
  scored_opportunity_count?: number | null;
  presented_opportunity_count?: number | null;
  stop_reason?: string | null;
  batch_stop_reason?: string | null;
  browse_quota_reset_at?: string | null;
  error_message?: string | null;
  raw_summary_json?: unknown;
};

export type SourcingBatch = {
  batch_id: string;
  sourcing_run_id: string;
  batch_sequence: number | null;
  status: string | null;
  requested_opportunity_count: number | null;
  qualifying_opportunity_count: number | null;
  cumulative_qualifying_count: number | null;
  seeds_searched: number | null;
  cumulative_seeds_searched: number | null;
  seeds_remaining: number | null;
  stop_reason: string | null;
  api_call_count?: number | null;
  funnel_json: unknown;
  started_at: string | null;
  completed_at: string | null;
};
