#!/usr/bin/env python3
"""Generate the Ferrium ArchiMate 3.2 model (Archi 5.x exchange XML) and SVG export.

The same layout specification feeds scripts/export_archimate_png.py so that the
native model, the scalable SVG and the presentation PNG stay aligned.

Usage:
    python scripts/generate_archimate.py
    python scripts/generate_archimate.py --output-dir diagrams
"""
from __future__ import annotations

import argparse
import html
import re
import textwrap
from pathlib import Path
from xml.etree import ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUTPUT_DIR = REPO_ROOT / "diagrams"

ARCH_NS = "http://www.archimatetool.com/archimate"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"

W, H = 1680, 1260
FONT_FAMILY = "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"

# Palette --------------------------------------------------------------------
CANVAS_BG = "#f4f7fb"
INK = "#0f172a"
INK_SOFT = "#475569"
LINE = "#cbd5e1"

KIND_STYLE = {
    "motivation": {"fill": "#f5f3ff", "border": "#c4b5fd", "accent": "#6d28d9"},
    "capability": {"fill": "#faf5ff", "border": "#d8b4fe", "accent": "#7c3aed"},
    "actor": {"fill": "#ecfeff", "border": "#a5f3fc", "accent": "#0891b2"},
    "process": {"fill": "#f0fdfa", "border": "#99f6e4", "accent": "#0d9488"},
    "experience": {"fill": "#eff6ff", "border": "#bfdbfe", "accent": "#3b82f6"},
    "service": {"fill": "#ffffff", "border": "#bfdbfe", "accent": "#2563eb"},
    "platform": {"fill": "#eef2ff", "border": "#c7d2fe", "accent": "#4f46e5"},
    "technology": {"fill": "#f8fafc", "border": "#cbd5e1", "accent": "#475569"},
    "wave": {"fill": "#fffbeb", "border": "#fde68a", "accent": "#d97706"},
    "plateau": {"fill": "#ecfdf5", "border": "#a7f3d0", "accent": "#059669"},
}

# Bands ----------------------------------------------------------------------
BANDS = [
    {"id": "strategy", "label": ["STRATEGY &", "MOTIVATION"], "y": 64, "h": 130,
     "color": "#5b21b6", "bg": "#fbf9ff", "border": "#ddd6fe"},
    {"id": "business", "label": ["BUSINESS"], "y": 210, "h": 164,
     "color": "#0e7490", "bg": "#f5feff", "border": "#a5f3fc"},
    {"id": "application", "label": ["APPLICATION"], "y": 390, "h": 362,
     "color": "#1d4ed8", "bg": "#f7faff", "border": "#bfdbfe"},
    {"id": "technology", "label": ["TECHNOLOGY"], "y": 768, "h": 194,
     "color": "#334155", "bg": "#f8fafc", "border": "#cbd5e1"},
    {"id": "implementation", "label": ["IMPLEMENTATION", "& MIGRATION"], "y": 978, "h": 258,
     "color": "#b45309", "bg": "#fffdf5", "border": "#fde68a"},
]

BAND_X, BAND_W, LABEL_W = 28, 1624, 128
CONTENT_X = 176
COL4_X = [176, 544, 912, 1280]
COL4_W = 352
COL5_X = [176, 470, 764, 1058, 1352]
COL5_W = 280
CAP_X = [492, 656, 820, 984, 1148, 1312, 1476]
CAP_W = 156

# Capabilities (C01-C20) -----------------------------------------------------
CAPABILITIES = [
    ("C01", "Order Capture & Customer Onboarding"),
    ("C02", "Dispatch Planning & Route Optimization"),
    ("C03", "Linehaul, Fleet & Driver Operations"),
    ("C04", "Warehouse & Cross-Dock Execution"),
    ("C05", "Last-Mile Delivery & Proof of Delivery"),
    ("C06", "Track & Trace & Visibility"),
    ("C07", "Telematics & Cold-Chain Monitoring"),
    ("C08", "Returns & Exception Management"),
    ("C09", "Pricing, Quoting & Contract Management"),
    ("C10", "Customer & Partner Self-Service"),
    ("C11", "Sales & Partner Network Management"),
    ("C12", "Billing, Settlement & Revenue Assurance"),
    ("C13", "Finance & Controlling"),
    ("C14", "Procurement & Vendor Management"),
    ("C15", "Workforce, Safety & Compliance"),
    ("C16", "Enterprise Risk, Cyber & Compliance"),
    ("C17", "Data, Analytics & Forecasting"),
    ("C18", "Integration & API Management"),
    ("C19", "IT Operations & Observability"),
    ("C20", "AI Decision Support & Automation"),
]

# Nodes shown in the main view -------------------------------------------------
# title is the full label used for the ArchiMate element / accessible SVG text.
# title_lines and sub_lines are explicit so SVG and PNG wrap identically.
NODES = [
    # Strategy & Motivation -------------------------------------------------
    {
        "id": "outcome", "element_id": "mot-outcome-2028", "kind": "motivation",
        "x": 176, "y": 88, "w": 300, "h": 88,
        "title": "Outcome 2028 — run applicativo −39% (€19,82M/anno), Tier 0 ≥99,95%, time-to-data <15 min",
        "title_lines": ["Outcome 2028"],
        "sub_lines": [
            "Run applicativo −39% (−€19,82M/anno)",
            "Tier 0 ≥99,95% · time-to-data <15 min",
            "Forecast MAPE 18% → 11% · AI governata",
        ],
        "title_size": 12.4, "sub_size": 9.2,
    },
    {
        "id": "cap-c01", "element_id": "cap-c01", "kind": "capability",
        "x": CAP_X[0], "y": 88, "w": CAP_W, "h": 88, "tag": "C01",
        "title": "C01 Order Capture & Customer Onboarding",
        "title_lines": ["Order Capture &", "Customer Onboarding"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c02", "element_id": "cap-c02", "kind": "capability",
        "x": CAP_X[1], "y": 88, "w": CAP_W, "h": 88, "tag": "C02",
        "title": "C02 Dispatch Planning & Route Optimization",
        "title_lines": ["Dispatch Planning", "& Route Optimization"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c05", "element_id": "cap-c05", "kind": "capability",
        "x": CAP_X[2], "y": 88, "w": CAP_W, "h": 88, "tag": "C05",
        "title": "C05 Last-Mile Delivery & Proof of Delivery",
        "title_lines": ["Last-Mile Delivery", "& Proof of Delivery"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c12", "element_id": "cap-c12", "kind": "capability",
        "x": CAP_X[3], "y": 88, "w": CAP_W, "h": 88, "tag": "C12",
        "title": "C12 Billing, Settlement & Revenue Assurance",
        "title_lines": ["Billing, Settlement", "& Revenue Assurance"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c17", "element_id": "cap-c17", "kind": "capability",
        "x": CAP_X[4], "y": 88, "w": CAP_W, "h": 88, "tag": "C17",
        "title": "C17 Data, Analytics & Forecasting",
        "title_lines": ["Data, Analytics", "& Forecasting"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c18", "element_id": "cap-c18", "kind": "capability",
        "x": CAP_X[5], "y": 88, "w": CAP_W, "h": 88, "tag": "C18",
        "title": "C18 Integration & API Management",
        "title_lines": ["Integration & API", "Management"],
        "title_size": 10.4,
    },
    {
        "id": "cap-c20", "element_id": "cap-c20", "kind": "capability",
        "x": CAP_X[6], "y": 88, "w": CAP_W, "h": 88, "tag": "C20",
        "title": "C20 AI Decision Support & Automation",
        "title_lines": ["AI Decision Support", "& Automation"],
        "title_size": 10.4,
    },
    # Business --------------------------------------------------------------
    {
        "id": "actor-customer", "element_id": "biz-actor-customer", "kind": "actor",
        "x": COL5_X[0], "y": 228, "w": COL5_W, "h": 56,
        "title": "Cliente B2B", "title_lines": ["Cliente B2B"],
        "sub_lines": ["Ordini, tracking, documenti, fatture"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "actor-driver", "element_id": "biz-actor-driver", "kind": "actor",
        "x": COL5_X[1], "y": 228, "w": COL5_W, "h": 56,
        "title": "Driver ultimo miglio", "title_lines": ["Driver ultimo miglio"],
        "sub_lines": ["Consegne, POD, anomalie"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "actor-partner", "element_id": "biz-actor-partner", "kind": "actor",
        "x": COL5_X[2], "y": 228, "w": COL5_W, "h": 56,
        "title": "Vettore partner", "title_lines": ["Vettore partner"],
        "sub_lines": ["Capacità, viaggi, documenti, settlement"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "actor-ops", "element_id": "biz-actor-ops", "kind": "actor",
        "x": COL5_X[3], "y": 228, "w": COL5_W, "h": 56,
        "title": "Operations & CS", "title_lines": ["Operations & CS"],
        "sub_lines": ["Pianificazione, eccezioni, assistenza"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "actor-finance", "element_id": "biz-actor-finance", "kind": "actor",
        "x": COL5_X[4], "y": 228, "w": COL5_W, "h": 56,
        "title": "Finance & Controlling", "title_lines": ["Finance & Controlling"],
        "sub_lines": ["Fatturazione, incassi, controlling"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "proc-order", "element_id": "biz-proc-order", "kind": "process",
        "x": COL4_X[0], "y": 298, "w": COL4_W, "h": 58,
        "title": "Order-to-Cash", "title_lines": ["Order-to-Cash"],
        "sub_lines": ["Ordini, quotazioni, conferme, variazioni"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "proc-plan", "element_id": "biz-proc-plan", "kind": "process",
        "x": COL4_X[1], "y": 298, "w": COL4_W, "h": 58,
        "title": "Plan-to-Deliver", "title_lines": ["Plan-to-Deliver"],
        "sub_lines": ["Dispatch, capacità, routing, linehaul"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "proc-delivery", "element_id": "biz-proc-delivery", "kind": "process",
        "x": COL4_X[2], "y": 298, "w": COL4_W, "h": 58,
        "title": "Delivery & POD", "title_lines": ["Delivery & POD"],
        "sub_lines": ["Consegna ultimo miglio, POD, resi"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "proc-billing", "element_id": "biz-proc-billing", "kind": "process",
        "x": COL4_X[3], "y": 298, "w": COL4_W, "h": 58,
        "title": "Billing & Settlement", "title_lines": ["Billing & Settlement"],
        "sub_lines": ["Fatturazione, SDI, settlement, riconciliazione"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    # Application — experience ------------------------------------------------
    {
        "id": "app-portal", "element_id": "app-portal", "kind": "experience",
        "x": COL4_X[0], "y": 412, "w": COL4_W, "h": 54,
        "title": "Customer & Partner Portal", "title_lines": ["Customer & Partner Portal"],
        "sub_lines": ["Next.js su AKS · self-service ordini, tracking, documenti"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "app-driverapp", "element_id": "app-driverapp", "kind": "experience",
        "x": COL4_X[1], "y": 412, "w": COL4_W, "h": 54,
        "title": "Driver App", "title_lines": ["Driver App"],
        "sub_lines": ["React Native offline-first · consegne, POD, anomalie"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "app-console", "element_id": "app-console", "kind": "experience",
        "x": COL4_X[2], "y": 412, "w": COL4_W, "h": 54,
        "title": "Operations Console", "title_lines": ["Operations Console"],
        "sub_lines": ["React + BFF · dispatch assistito, eccezioni, customer service"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    {
        "id": "app-edi", "element_id": "app-edi", "kind": "experience",
        "x": COL4_X[3], "y": 412, "w": COL4_W, "h": 54,
        "title": "Managed EDI / B2B API", "title_lines": ["Managed EDI / B2B API"],
        "sub_lines": ["AS2 · EDIFACT · API partner con mTLS"],
        "title_size": 11.2, "sub_size": 9.1,
    },
    # Application — domain services S1-S8 ------------------------------------
    {
        "id": "app-s1", "element_id": "app-s1", "kind": "service",
        "x": COL4_X[0], "y": 491, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S1 Customer & Partner", "title_lines": ["S1 · Customer & Partner"],
        "sub_lines": ["Anagrafica clienti/partner, onboarding, consensi, master data"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s2", "element_id": "app-s2", "kind": "service",
        "x": COL4_X[1], "y": 491, "w": COL4_W, "h": 59, "badge": "T0", "badge_tier": 0,
        "title": "S2 Order & Returns", "title_lines": ["S2 · Order & Returns"],
        "sub_lines": ["Ordini, validazione, quotazioni, resi ed eccezioni"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s3", "element_id": "app-s3", "kind": "service",
        "x": COL4_X[2], "y": 491, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S3 Pricing & Quote", "title_lines": ["S3 · Pricing & Quote"],
        "sub_lines": ["Listini, regole di prezzo, quotazioni, margine"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s4", "element_id": "app-s4", "kind": "service",
        "x": COL4_X[3], "y": 491, "w": COL4_W, "h": 59, "badge": "T0", "badge_tier": 0,
        "title": "S4 Dispatch & Routing", "title_lines": ["S4 · Dispatch & Routing"],
        "sub_lines": ["Piani di dispatch, routing SaaS, assegnazioni, what-if"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s5", "element_id": "app-s5", "kind": "service",
        "x": COL4_X[0], "y": 558, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S5 Linehaul & Fleet", "title_lines": ["S5 · Linehaul & Fleet"],
        "sub_lines": ["Viaggi, driver, veicoli, turni, capacità e telemetria"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s6", "element_id": "app-s6", "kind": "service",
        "x": COL4_X[1], "y": 558, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S6 Last Mile & POD", "title_lines": ["S6 · Last Mile & POD"],
        "sub_lines": ["Task di consegna, tentativi, POD ed evidenze"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s7", "element_id": "app-s7", "kind": "service",
        "x": COL4_X[2], "y": 558, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S7 Visibility & Events", "title_lines": ["S7 · Visibility & Events"],
        "sub_lines": ["Event log spedizioni, ETA predittivo, cold-chain alert, webhook"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    {
        "id": "app-s8", "element_id": "app-s8", "kind": "service",
        "x": COL4_X[3], "y": 558, "w": COL4_W, "h": 59, "badge": "T1", "badge_tier": 1,
        "title": "S8 Billing & Settlement", "title_lines": ["S8 · Billing & Settlement"],
        "sub_lines": ["Fatturazione, SDI, settlement, riconciliazione, revenue assurance"],
        "title_size": 11.4, "sub_size": 9.0,
    },
    # Application — shared platform ------------------------------------------
    {
        "id": "app-api-gateway", "element_id": "app-api-gateway", "kind": "platform",
        "x": COL4_X[0], "y": 644, "w": COL4_W, "h": 86,
        "title": "API & Event Gateway", "title_lines": ["API & Event Gateway"],
        "sub_lines": [
            "Kong Gateway Enterprise su AKS · OAuth 2.1, rate limit, WAF",
            "Azure Event Hubs (Kafka API) · CloudEvents, schema registry, DLQ",
        ],
        "title_size": 11.6, "sub_size": 9.0,
    },
    {
        "id": "app-lakehouse", "element_id": "app-lakehouse", "kind": "platform",
        "x": COL4_X[1], "y": 644, "w": COL4_W, "h": 86,
        "title": "Lakehouse & Data Products", "title_lines": ["Lakehouse & Data Products"],
        "sub_lines": [
            "Databricks + Delta Lake + Unity Catalog",
            "Bronze/Silver/Gold · CDC Debezium · data contract e qualità",
        ],
        "title_size": 11.6, "sub_size": 9.0,
    },
    {
        "id": "app-ai-gateway", "element_id": "app-ai-gateway", "kind": "platform",
        "x": COL4_X[2], "y": 644, "w": COL4_W, "h": 86,
        "title": "AI Gateway & AI Services", "title_lines": ["AI Gateway & AI Services"],
        "sub_lines": [
            "Kong AI Gateway + Azure OpenAI EU · routing e caching",
            "Token budget, DLP, eval suite, human oversight, kill switch",
        ],
        "title_size": 11.6, "sub_size": 9.0,
    },
    {
        "id": "app-finops-obs", "element_id": "app-finops-obs", "kind": "platform",
        "x": COL4_X[3], "y": 644, "w": COL4_W, "h": 86,
        "title": "FinOps & Observability", "title_lines": ["FinOps & Observability"],
        "sub_lines": [
            "FOCUS + Cost Management + Kubecost · showback → chargeback",
            "OpenTelemetry + ObservaCloud · SLO, error budget, anomalie",
        ],
        "title_size": 11.6, "sub_size": 9.0,
    },
    # Technology -------------------------------------------------------------
    {
        "id": "tech-aks-eventhubs", "element_id": "tech-aks-eventhubs", "kind": "technology",
        "x": COL4_X[0], "y": 796, "w": COL4_W, "h": 132,
        "title": "AKS & Event Backbone (Azure EU)", "title_lines": ["AKS & Event Backbone"],
        "sub_lines": [
            "AKS multi-zone · workload identity · GitOps",
            "Kong Enterprise HA · WAF / API runtime",
            "Azure Event Hubs (Kafka API)",
            "Schema registry · DLQ · replay · CDC",
        ],
        "title_size": 11.6, "sub_size": 9.3,
    },
    {
        "id": "tech-lakehouse", "element_id": "tech-lakehouse", "kind": "technology",
        "x": COL4_X[1], "y": 796, "w": COL4_W, "h": 132,
        "title": "Databricks Lakehouse (Delta + Unity Catalog)", "title_lines": ["Databricks Lakehouse"],
        "sub_lines": [
            "Databricks + Delta Lake su ADLS Gen2 (EU)",
            "Unity Catalog · ACL, lineage, mascheramento PII",
            "dbt · Power BI · MLflow",
            "Cluster policy e budget per dominio",
        ],
        "title_size": 11.6, "sub_size": 9.3,
    },
    {
        "id": "tech-ai-security", "element_id": "tech-ai-security", "kind": "technology",
        "x": COL4_X[2], "y": 796, "w": COL4_W, "h": 132,
        "title": "AI Runtime & Zero-Trust Security (Azure EU)", "title_lines": ["AI Runtime & Zero-Trust"],
        "sub_lines": [
            "Azure OpenAI EU · modelli in allowlist",
            "Microsoft Entra ID / External ID · Key Vault",
            "WAF · DLP · Defender · private endpoint / CMK",
            "Policy as code · audit e residenza UE",
        ],
        "title_size": 11.6, "sub_size": 9.3,
    },
    {
        "id": "tech-finops-obs", "element_id": "tech-finops-obs", "kind": "technology",
        "x": COL4_X[3], "y": 796, "w": COL4_W, "h": 132,
        "title": "FinOps, Observability & DR", "title_lines": ["FinOps, Observability & DR"],
        "sub_lines": [
            "Azure Cost Management / FOCUS · Kubecost",
            "Token Ledger · budget, anomaly detection",
            "OpenTelemetry · ObservaCloud · SLO",
            "Backup e DR test su Sweden Central",
        ],
        "title_size": 11.6, "sub_size": 9.3,
    },
    # Implementation & Migration --------------------------------------------
    {
        "id": "work-wave-0", "element_id": "work-wave-0", "kind": "wave",
        "x": COL4_X[0], "y": 1014, "w": COL4_W, "h": 140, "tag": "WAVE 0",
        "title": "Wave 0 — Fondamenta piattaforma (Q1 2027)",
        "title_lines": ["Fondamenta piattaforma"],
        "sub_lines": [
            "Q1 2027 · API/Event Gateway, identità, osservabilità,",
            "FinOps, AI Gateway · freeze nuovi moduli su A01",
            "4 quick win → €1,62M run-rate (payback 3,8 mesi)",
        ],
        "title_size": 11.4, "sub_size": 9.1,
    },
    {
        "id": "work-wave-1", "element_id": "work-wave-1", "kind": "wave",
        "x": COL4_X[1], "y": 1014, "w": COL4_W, "h": 140, "tag": "WAVE 1",
        "title": "Wave 1 — Estrazione domini e canali (Apr–Dic 2027)",
        "title_lines": ["Estrazione domini e canali"],
        "sub_lines": [
            "Apr–Dic 2027 · S1–S4, S6–S8; portali, Driver App,",
            "lakehouse; decommissioning A05, A12, A13, A19,",
            "A22, A23, A30 · exit run-rate €14,22M",
        ],
        "title_size": 11.4, "sub_size": 9.1,
    },
    {
        "id": "work-wave-2", "element_id": "work-wave-2", "kind": "wave",
        "x": COL4_X[2], "y": 1014, "w": COL4_W, "h": 140, "tag": "WAVE 2",
        "title": "Wave 2 — Piattaforma completa (2028)",
        "title_lines": ["Piattaforma completa"],
        "sub_lines": [
            "2028 · S5 Linehaul & Fleet, ERP S/4HANA, WMS API,",
            "cold-chain; migrazione moduli residui; DR test Tier 0;",
            "A01 spento Q4 2028 · run target €31,03M/anno",
        ],
        "title_size": 11.4, "sub_size": 9.1,
    },
    {
        "id": "plateau-target", "element_id": "plateau-target", "kind": "plateau",
        "x": COL4_X[3], "y": 1014, "w": COL4_W, "h": 140, "tag": "PLATEAU Q4 2028",
        "title": "Plateau Q4 2028 — Target Architecture",
        "title_lines": ["Target Architecture 2028"],
        "sub_lines": [
            "Run €31,03M/anno · saving €19,82M/anno (−39%)",
            "Tier 0 ≥99,95% · time-to-data <15 min",
            "Nessun modulo attivo su A01 · zero waiver scaduti",
        ],
        "title_size": 11.4, "sub_size": 9.1,
    },
]

# Flows drawn between bands and cards (also used for ArchiMate view connections) ---
PLATFORM_TECH_LINKS = [
    # (platform node id, technology node id, color)
    ("app-api-gateway", "tech-aks-eventhubs", "#2563eb"),
    ("app-lakehouse", "tech-lakehouse", "#2563eb"),
    ("app-ai-gateway", "tech-ai-security", "#2563eb"),
    ("app-finops-obs", "tech-finops-obs", "#2563eb"),
]
WAVE_NODE_IDS = ["work-wave-0", "work-wave-1", "work-wave-2", "plateau-target"]

# ArchiMate model elements ----------------------------------------------------
# (id, type, name, folder, documentation)
MODEL_ELEMENTS = [
    # Motivation
    ("mot-outcome-2028", "Outcome",
     "Outcome 2028 — run applicativo −39% (€19,82M/anno), Tier 0 ≥99,95%, time-to-data <15 min",
     "motivation", "Outcome economico e operativo del programma 2027–2028."),
    ("mot-goal-composable", "Goal", "Piattaforma composable API-first, EU-sovereign e governata",
     "motivation", "Obiettivo architetturale al 2028."),
    ("mot-principle-api", "Principle", "API-first e contratti versionati; nessun accesso diretto ai DB tra domini",
     "motivation", "Principio architetturale; guardrail API-001/API-002/SEC-001."),
    ("mot-driver-cost", "Driver", "Ridurre il run applicativo del 39% e il debito tecnico del monolite",
     "motivation", "Driver economico e tecnologico del programma."),
    # Strategy
    ("vs-order-to-cash", "ValueStream", "Order-to-Cash end-to-end", "strategy",
     "Value stream principale: ordine → dispatch → consegna → POD → fatturazione → incasso."),
]
for code, name in CAPABILITIES:
    MODEL_ELEMENTS.append((f"cap-{code.lower()}", "Capability", f"{code} {name}", "strategy",
                           "Capacità di business dalla Business Capability Map (docs/01)."))

MODEL_ELEMENTS += [
    # Business — actors, roles, processes, services
    ("biz-actor-customer", "BusinessActor", "Cliente B2B", "business", None),
    ("biz-actor-driver", "BusinessActor", "Driver ultimo miglio", "business", None),
    ("biz-actor-partner", "BusinessActor", "Vettore partner", "business", None),
    ("biz-actor-ops", "BusinessActor", "Operations & CS", "business", None),
    ("biz-actor-finance", "BusinessActor", "Finance & Controlling", "business", None),
    ("biz-role-ops", "BusinessRole", "Operations Planner", "business", None),
    ("biz-role-cs", "BusinessRole", "Customer Service Specialist", "business", None),
    ("biz-role-finance", "BusinessRole", "Finance Controller", "business", None),
    ("biz-proc-order", "BusinessProcess", "Order-to-Cash", "business",
     "Acquisizione ordini, validazione, quotazioni, conferme e variazioni."),
    ("biz-proc-plan", "BusinessProcess", "Plan-to-Deliver", "business",
     "Pianificazione dispatch, capacità, routing e linehaul."),
    ("biz-proc-delivery", "BusinessProcess", "Delivery & POD", "business",
     "Consegna ultimo miglio, tentativi, POD, resi ed eccezioni."),
    ("biz-proc-billing", "BusinessProcess", "Billing & Settlement", "business",
     "Fatturazione, SDI, settlement vettori, riconciliazione e revenue assurance."),
    ("biz-svc-order", "BusinessService", "Order-to-Cash Service", "business", None),
    ("biz-svc-plan", "BusinessService", "Plan-to-Deliver Service", "business", None),
    ("biz-svc-delivery", "BusinessService", "Delivery & POD Service", "business", None),
    ("biz-svc-billing", "BusinessService", "Billing & Settlement Service", "business", None),
    # Application — experience, domain services, platform, data objects
    ("app-portal", "ApplicationComponent", "Customer & Partner Portal", "application",
     "Next.js su AKS; self-service ordini, tracking e documenti per clienti e partner."),
    ("app-driverapp", "ApplicationComponent", "Driver App", "application",
     "React Native offline-first; consegne, POD e anomalie."),
    ("app-console", "ApplicationComponent", "Operations Console", "application",
     "React + BFF; dispatch assistito, eccezioni e customer service."),
    ("app-edi", "ApplicationComponent", "Managed EDI / B2B API", "application",
     "AS2, EDIFACT e API partner con mTLS; sostituisce EDI Gateway (A28)."),
]
APP_SERVICES = [
    ("app-s1", "S1 Customer & Partner", "Anagrafica clienti/partner, onboarding, consensi, master data."),
    ("app-s2", "S2 Order & Returns", "Ordini, validazione, quotazioni, resi ed eccezioni. Tier 0."),
    ("app-s3", "S3 Pricing & Quote", "Listini, regole di prezzo, quotazioni e marginalità."),
    ("app-s4", "S4 Dispatch & Routing", "Piani di dispatch, routing SaaS, assegnazioni e what-if. Tier 0."),
    ("app-s5", "S5 Linehaul & Fleet", "Viaggi, driver, veicoli, turni, capacità e telemetria."),
    ("app-s6", "S6 Last Mile & POD", "Task di consegna, tentativi, POD ed evidenze."),
    ("app-s7", "S7 Visibility & Events", "Event log spedizioni, ETA predittivo, cold-chain alert, webhook."),
    ("app-s8", "S8 Billing & Settlement", "Fatturazione, SDI, settlement, riconciliazione e revenue assurance."),
]
for sid, sname, sdoc in APP_SERVICES:
    MODEL_ELEMENTS.append((sid, "ApplicationService", sname, "application", sdoc))

MODEL_ELEMENTS += [
    ("app-api-gateway", "ApplicationComponent", "API & Event Gateway", "application",
     "Kong Gateway Enterprise su AKS + Azure Event Hubs (Kafka API); north-south e eventi."),
    ("app-lakehouse", "ApplicationComponent", "Lakehouse & Data Products", "application",
     "Databricks + Delta Lake + Unity Catalog; bronze/silver/gold e data product di dominio."),
    ("app-ai-gateway", "ApplicationComponent", "AI Gateway & AI Services", "application",
     "Kong AI Gateway + Azure OpenAI EU; routing, token budget, DLP, eval e kill switch."),
    ("app-finops-obs", "ApplicationComponent", "FinOps & Observability", "application",
     "FOCUS, Kubecost, Token Ledger, OpenTelemetry e ObservaCloud."),
    ("data-customer", "DataObject", "Customer & Partner Master Data", "application",
     "Dati identificativi, contatti, consensi e profilo partner; classificazione confidential."),
    ("data-order", "DataObject", "Ordine di trasporto", "application",
     "Ordine, righe, servizio, stato e eccezioni; owner S2."),
    ("data-delivery-pod", "DataObject", "Delivery & Proof of Delivery", "application",
     "Task di consegna, tentativi, firma, foto e documento POD; owner S6."),
    ("data-shipment-event", "DataObject", "Event Log Spedizione ed ETA", "application",
     "Eventi CloudEvents, stato, ETA predittivo e alert cold-chain; owner S7."),
    ("data-invoice", "DataObject", "Fattura e Settlement", "application",
     "Fattura, invio SDI, settlement vettori e riconciliazione; owner S8."),
    ("data-data-product", "DataObject", "Data Product di dominio", "application",
     "Dataset governato con contratto, freschezza, qualità, owner e retention."),
    # Technology
    ("tech-aks-eventhubs", "Node", "AKS & Event Backbone (Azure EU)", "technology",
     "AKS multi-zone, Kong Enterprise HA, Azure Event Hubs (Kafka API), schema registry, DLQ e replay."),
    ("tech-lakehouse", "Node", "Databricks Lakehouse (Delta + Unity Catalog)", "technology",
     "Databricks, Delta Lake, Unity Catalog, ADLS Gen2 EU, dbt, Power BI e MLflow."),
    ("tech-ai-security", "Node", "AI Runtime & Zero-Trust Security (Azure EU)", "technology",
     "Azure OpenAI EU, Entra ID/External ID, Key Vault, WAF, DLP, Defender, private endpoint e CMK."),
    ("tech-finops-obs", "Node", "FinOps, Observability & DR", "technology",
     "Azure Cost Management/FOCUS, Kubecost, Token Ledger, OpenTelemetry/ObservaCloud e DR."),
    ("tech-landingzone", "Node", "Azure EU Landing Zone — Italy North", "technology",
     "Landing zone IaC, Azure Policy, hub/spoke di rete, private endpoint e log centralizzati."),
    ("tech-dr", "Node", "Sweden Central — Disaster Recovery", "technology",
     "Regione secondaria UE per backup, replica dati e DR test Tier 0."),
    ("tech-entra", "SystemSoftware", "Microsoft Entra ID / External ID", "technology", None),
    ("tech-keyvault", "SystemSoftware", "Azure Key Vault", "technology", None),
    ("tech-openai", "SystemSoftware", "Azure OpenAI EU (modelli in allowlist)", "technology", None),
    ("tech-observacloud", "SystemSoftware", "ObservaCloud + OpenTelemetry", "technology", None),
    ("tech-focus", "SystemSoftware", "FOCUS FinOps Data Store & Token Ledger", "technology", None),
    # Implementation & Migration
    ("work-wave-0", "WorkPackage", "Wave 0 — Fondamenta piattaforma (Q1 2027)", "implementation",
     "Gateway, eventi, identità, osservabilità, FinOps, AI Gateway e 4 quick win."),
    ("work-wave-1", "WorkPackage", "Wave 1 — Estrazione domini e canali (Apr–Dic 2027)", "implementation",
     "S1–S4, S6–S8; portali, Driver App, lakehouse; decommissioning applicazioni consolidate."),
    ("work-wave-2", "WorkPackage", "Wave 2 — Piattaforma completa (2028)", "implementation",
     "S5, ERP S/4HANA, WMS API, cold-chain, migrazione moduli residui e spegnimento A01."),
    ("plateau-target", "Plateau", "Plateau Q4 2028 — Target Architecture", "implementation",
     "Run target €31,03M/anno, saving €19,82M/anno, A01 spento, zero waiver scaduti."),
    ("deliv-target", "Deliverable", "Target Architecture 2028", "implementation",
     "Architettura target API-first, event-driven, data-driven e AI-governata."),
    ("gap-legacy-a01", "Gap", "Gap — monolite FREIGHT-ONE (A01)", "implementation",
     "Monolite 1,1M LOC, 42 integrazioni point-to-point; da spegnere entro Q4 2028."),
    ("gap-esb-a23", "Gap", "Gap — ESB legacy ed EDI point-to-point (A23/A28)", "implementation",
     "Integrazioni rigide e costose; sostituite da Kong, Event Hubs e Managed EDI."),
    ("gap-edw-a22", "Gap", "Gap — EDW/ETL batch e forecast Excel (A21/A22/A30)", "implementation",
     "Latenza 24h e dati non governati; sostituiti dal lakehouse e dai data product."),
    ("gap-ai-shadow", "Gap", "Gap — piloti AI non governati (A29)", "implementation",
     "Assenza di registro, budget, DLP e kill switch; chiuso dal consolidamento su AI Gateway."),
    ("impl-gate-1", "ImplementationEvent", "Gate 1 — Quick win e fondamenta (Q1 2027)", "implementation", None),
    ("impl-gate-4", "ImplementationEvent", "Gate 4 — Decommissioning A01 (Q4 2028)", "implementation", None),
]

# Relations: (id, type, source, target, name, extra)
# extra may contain {"accessType": "ReadWrite"}
MODEL_RELATIONS = []

# Capabilities realize the 2028 outcome
for code, _name in CAPABILITIES:
    MODEL_RELATIONS.append((f"rel-cap-{code.lower()}-outcome", "RealizationRelationship",
                             f"cap-{code.lower()}", "mot-outcome-2028", "realizza", None))

# Business assignments and realizations
BUSINESS_ASSIGNMENTS = [
    ("rel-actor-customer-order", "biz-actor-customer", "biz-proc-order"),
    ("rel-actor-customer-billing", "biz-actor-customer", "biz-proc-billing"),
    ("rel-actor-driver-delivery", "biz-actor-driver", "biz-proc-delivery"),
    ("rel-actor-partner-plan", "biz-actor-partner", "biz-proc-plan"),
    ("rel-actor-ops-plan", "biz-actor-ops", "biz-proc-plan"),
    ("rel-actor-ops-delivery", "biz-actor-ops", "biz-proc-delivery"),
    ("rel-actor-finance-billing", "biz-actor-finance", "biz-proc-billing"),
    ("rel-role-ops-plan", "biz-role-ops", "biz-proc-plan"),
    ("rel-role-cs-order", "biz-role-cs", "biz-proc-order"),
    ("rel-role-finance-billing", "biz-role-finance", "biz-proc-billing"),
]
for rid, src, tgt in BUSINESS_ASSIGNMENTS:
    MODEL_RELATIONS.append((rid, "AssignmentRelationship", src, tgt, "assegnato a", None))

for rid, src, tgt in [
    ("rel-proc-order-svc", "biz-proc-order", "biz-svc-order"),
    ("rel-proc-plan-svc", "biz-proc-plan", "biz-svc-plan"),
    ("rel-proc-delivery-svc", "biz-proc-delivery", "biz-svc-delivery"),
    ("rel-proc-billing-svc", "biz-proc-billing", "biz-svc-billing"),
]:
    MODEL_RELATIONS.append((rid, "RealizationRelationship", src, tgt, "realizza", None))

# Domain services serve business processes
SERVICE_PROCESS_LINKS = [
    ("rel-s1-order", "app-s1", "biz-proc-order", "serve customer & partner"),
    ("rel-s2-order", "app-s2", "biz-proc-order", "serve ordini e resi"),
    ("rel-s3-order", "app-s3", "biz-proc-order", "serve pricing e quotazioni"),
    ("rel-s4-plan", "app-s4", "biz-proc-plan", "serve dispatch e routing"),
    ("rel-s5-plan", "app-s5", "biz-proc-plan", "serve capacità e linehaul"),
    ("rel-s6-delivery", "app-s6", "biz-proc-delivery", "serve consegne e POD"),
    ("rel-s7-delivery", "app-s7", "biz-proc-delivery", "serve tracking ed eventi"),
    ("rel-s8-billing", "app-s8", "biz-proc-billing", "serve billing e settlement"),
]
for rid, src, tgt, name in SERVICE_PROCESS_LINKS:
    MODEL_RELATIONS.append((rid, "ServingRelationship", src, tgt, name, None))

# Platform components serve domain services
for rid, src, tgt, name in [
    ("rel-gw-s2", "app-api-gateway", "app-s2", "espone API ordini"),
    ("rel-gw-s4", "app-api-gateway", "app-s4", "espone API dispatch"),
    ("rel-gw-s6", "app-api-gateway", "app-s6", "espone API last mile"),
    ("rel-gw-s8", "app-api-gateway", "app-s8", "espone API billing"),
    ("rel-lake-s7", "app-lakehouse", "app-s7", "alimenta event log e ETA"),
    ("rel-lake-ai", "app-lakehouse", "app-ai-gateway", "fornisce dati e feature governate"),
    ("rel-ai-s1", "app-ai-gateway", "app-s1", "estrazione documenti"),
    ("rel-finops-gw", "app-finops-obs", "app-api-gateway", "metering API e token"),
]:
    MODEL_RELATIONS.append((rid, "ServingRelationship", src, tgt, name, None))

# Access relationships to data objects
for rid, src, tgt, access in [
    ("rel-access-s1-customer", "app-s1", "data-customer", "ReadWrite"),
    ("rel-access-s2-order", "app-s2", "data-order", "ReadWrite"),
    ("rel-access-s3-order", "app-s3", "data-order", "Read"),
    ("rel-access-s4-order", "app-s4", "data-order", "Read"),
    ("rel-access-s6-pod", "app-s6", "data-delivery-pod", "ReadWrite"),
    ("rel-access-s7-events", "app-s7", "data-shipment-event", "ReadWrite"),
    ("rel-access-s8-invoice", "app-s8", "data-invoice", "ReadWrite"),
    ("rel-lake-product", "app-lakehouse", "data-data-product", "ReadWrite"),
    ("rel-finops-product", "app-finops-obs", "data-data-product", "Read"),
]:
    MODEL_RELATIONS.append((rid, "AccessRelationship", src, tgt, access, {"accessType": access}))

# Technology hosting/assignment to application platform
TECH_HOST_RELATIONS = [
    ("rel-tech-aks-gateway", "tech-aks-eventhubs", "app-api-gateway", "esegue su AKS / Event Hubs"),
    ("rel-tech-lakehouse", "tech-lakehouse", "app-lakehouse", "esegue su Databricks"),
    ("rel-tech-ai-security", "tech-ai-security", "app-ai-gateway", "esegue su runtime AI sicuro"),
    ("rel-tech-finops-obs", "tech-finops-obs", "app-finops-obs", "esegue su stack FinOps/O11y"),
]
for rid, src, tgt, name in TECH_HOST_RELATIONS:
    MODEL_RELATIONS.append((rid, "AssignmentRelationship", src, tgt, name, None))

# Extra technology relations
for rid, typ, src, tgt, name in [
    ("rel-landing-zone-dr", "AssociationRelationship", "tech-landingzone", "tech-dr", "DR su regione secondaria UE"),
    ("rel-ai-openai", "CompositionRelationship", "tech-ai-security", "tech-openai", "include"),
    ("rel-ai-keyvault", "CompositionRelationship", "tech-ai-security", "tech-keyvault", "include"),
    ("rel-ai-entra", "CompositionRelationship", "tech-ai-security", "tech-entra", "include"),
    ("rel-finops-obs-cloud", "CompositionRelationship", "tech-finops-obs", "tech-observacloud", "include"),
    ("rel-finops-focus", "CompositionRelationship", "tech-finops-obs", "tech-focus", "include"),
]:
    MODEL_RELATIONS.append((rid, typ, src, tgt, name, None))

# Implementation relations
for rid, typ, src, tgt, name in [
    ("rel-wave0-wave1", "TriggeringRelationship", "work-wave-0", "work-wave-1", "abilita"),
    ("rel-wave1-wave2", "TriggeringRelationship", "work-wave-1", "work-wave-2", "abilita"),
    ("rel-wave2-plateau", "AssociationRelationship", "work-wave-2", "plateau-target", "consegue"),
    ("rel-wave2-deliverable", "RealizationRelationship", "work-wave-2", "deliv-target", "realizza"),
    ("rel-wave1-gap-esb", "AssociationRelationship", "work-wave-1", "gap-esb-a23", "chiude"),
    ("rel-wave1-gap-edw", "AssociationRelationship", "work-wave-1", "gap-edw-a22", "chiude"),
    ("rel-wave0-gap-ai", "AssociationRelationship", "work-wave-0", "gap-ai-shadow", "chiude"),
    ("rel-wave2-gap-a01", "AssociationRelationship", "work-wave-2", "gap-legacy-a01", "chiude"),
    ("rel-gate1-wave0", "TriggeringRelationship", "impl-gate-1", "work-wave-0", "autorizza"),
    ("rel-gate4-wave2", "TriggeringRelationship", "impl-gate-4", "work-wave-2", "verifica"),
]:
    MODEL_RELATIONS.append((rid, typ, src, tgt, name, None))


def build_view_main():
    """Return the main view layout (shared by SVG/PNG and ArchiMate XML)."""
    node_by_id = {n["id"]: n for n in NODES}
    objects = []
    for n in NODES:
        objects.append({
            "object_id": f"dobj-main-{n['id']}",
            "element_id": n["element_id"],
            "x": n["x"], "y": n["y"], "w": n["w"], "h": n["h"],
        })

    connections = []
    # Platform -> technology anchors (source is the technology node at the top of
    # the connection, target is the platform node below; anchors are relative).
    for i, (platform_id, tech_id, _color) in enumerate(PLATFORM_TECH_LINKS):
        platform = node_by_id[platform_id]
        tech = node_by_id[tech_id]
        connections.append({
            "id": f"conn-main-tech-{i}",
            "source_obj": f"dobj-main-{tech_id}",
            "target_obj": f"dobj-main-{platform_id}",
            "relationship_id": TECH_HOST_RELATIONS[i][0],
            "source_anchor": (tech["w"] // 2, 0),
            "target_anchor": (platform["w"] // 2, platform["h"]),
        })
    # Wave chain (left-to-right)
    wave_rel_ids = ["rel-wave0-wave1", "rel-wave1-wave2", "rel-wave2-plateau"]
    for i in range(3):
        left = node_by_id[WAVE_NODE_IDS[i]]
        right = node_by_id[WAVE_NODE_IDS[i + 1]]
        connections.append({
            "id": f"conn-main-wave-{i}",
            "source_obj": f"dobj-main-{left['id']}",
            "target_obj": f"dobj-main-{right['id']}",
            "relationship_id": wave_rel_ids[i],
            "source_anchor": (left["w"], left["h"] // 2),
            "target_anchor": (0, right["h"] // 2),
        })
    return {
        "id": "view-ferrium-target-2028",
        "name": "Ferrium Target Architecture 2028",
        "width": W, "height": H,
        "objects": objects,
        "connections": connections,
    }


def build_view_roadmap():
    """Second editable view: waves, plateau, deliverable and gaps closed."""
    objects_spec = [
        ("work-wave-0", 40, 70, 340, 110),
        ("work-wave-1", 430, 70, 340, 110),
        ("work-wave-2", 820, 70, 340, 110),
        ("plateau-target", 820, 270, 340, 120),
        ("deliv-target", 430, 270, 340, 120),
        ("gap-ai-shadow", 40, 270, 340, 120),
        ("gap-esb-a23", 40, 450, 340, 110),
        ("gap-edw-a22", 430, 450, 340, 110),
        ("gap-legacy-a01", 820, 450, 340, 110),
    ]
    objects = [{
        "object_id": f"dobj-roadmap-{eid}",
        "element_id": eid,
        "x": x, "y": y, "w": w, "h": h,
    } for eid, x, y, w, h in objects_spec]
    connections = [
        {
            "id": "conn-roadmap-wave-0", "source_obj": "dobj-roadmap-work-wave-0",
            "target_obj": "dobj-roadmap-work-wave-1", "relationship_id": "rel-wave0-wave1",
            "source_anchor": (340, 55), "target_anchor": (0, 55),
        },
        {
            "id": "conn-roadmap-wave-1", "source_obj": "dobj-roadmap-work-wave-1",
            "target_obj": "dobj-roadmap-work-wave-2", "relationship_id": "rel-wave1-wave2",
            "source_anchor": (340, 55), "target_anchor": (0, 55),
        },
        {
            "id": "conn-roadmap-wave-2", "source_obj": "dobj-roadmap-work-wave-2",
            "target_obj": "dobj-roadmap-plateau-target", "relationship_id": "rel-wave2-plateau",
            "source_anchor": (170, 110), "target_anchor": (170, 0),
        },
        {
            "id": "conn-roadmap-deliverable", "source_obj": "dobj-roadmap-work-wave-2",
            "target_obj": "dobj-roadmap-deliv-target", "relationship_id": "rel-wave2-deliverable",
            "source_anchor": (0, 110), "target_anchor": (340, 0),
        },
    ]
    return {
        "id": "view-ferrium-transition-roadmap",
        "name": "Transition Roadmap",
        "width": 1200, "height": 600,
        "objects": objects,
        "connections": connections,
    }


VIEW_MAIN = build_view_main()
VIEW_ROADMAP = build_view_roadmap()


def build_archimate_xml() -> ET.ElementTree:
    ET.register_namespace("archimate", ARCH_NS)
    ET.register_namespace("xsi", XSI_NS)
    xsi_type = f"{{{XSI_NS}}}type"
    root = ET.Element(f"{{{ARCH_NS}}}model", {
        "name": "Ferrium Composable Logistics Platform — Target Architecture 2028",
        "id": "model-ferrium-target-2028",
        "version": "5.0.0",
    })

    def add_folder(fid, name, ftype):
        return ET.SubElement(root, f"{{{ARCH_NS}}}folder", {"name": name, "id": fid, "type": ftype})

    folder_meta = [
        ("motivation", "Motivation", "motivation"),
        ("strategy", "Strategy", "strategy"),
        ("business", "Business", "business"),
        ("application", "Application", "application"),
        ("technology", "Technology", "technology"),
        ("implementation", "Implementation & Migration", "implementation"),
    ]
    folders = {key: add_folder(f"folder-{key}", label, ftype) for key, label, ftype in folder_meta}
    for eid, etype, name, folder_key, documentation in MODEL_ELEMENTS:
        el = ET.SubElement(folders[folder_key], f"{{{ARCH_NS}}}element", {
            "id": eid, xsi_type: f"archimate:{etype}", "name": name,
        })
        if documentation:
            doc = ET.SubElement(el, f"{{{ARCH_NS}}}documentation")
            doc.text = documentation

    relations_folder = add_folder("folder-relations", "Relations", "relations")
    seen_rel_ids = set()
    for rid, rtype, src, tgt, name, extra in MODEL_RELATIONS:
        if rid in seen_rel_ids:
            raise ValueError(f"Duplicate relationship id: {rid}")
        seen_rel_ids.add(rid)
        attrs = {"id": rid, xsi_type: f"archimate:{rtype}", "source": src, "target": tgt}
        if name:
            attrs["name"] = name
        if extra:
            for key, value in extra.items():
                attrs[key] = str(value)
        ET.SubElement(relations_folder, f"{{{ARCH_NS}}}element", attrs)

    views_folder = add_folder("folder-views", "Views", "diagrams")
    for view in (VIEW_MAIN, VIEW_ROADMAP):
        dm = ET.SubElement(views_folder, f"{{{ARCH_NS}}}element", {
            "id": view["id"], xsi_type: "archimate:ArchimateDiagramModel", "name": view["name"],
        })
        for obj in view["objects"]:
            child = ET.SubElement(dm, f"{{{ARCH_NS}}}child", {
                "id": obj["object_id"], xsi_type: "archimate:DiagramObject",
                "archimateElement": obj["element_id"],
            })
            ET.SubElement(child, f"{{{ARCH_NS}}}bounds", {
                "x": str(obj["x"]), "y": str(obj["y"]),
                "width": str(obj["w"]), "height": str(obj["h"]),
            })
        for conn in view["connections"]:
            child = ET.SubElement(dm, f"{{{ARCH_NS}}}child", {
                "id": conn["id"], xsi_type: "archimate:Connection",
                "source": conn["source_obj"], "target": conn["target_obj"],
                "archimateRelationship": conn["relationship_id"],
            })
            ET.SubElement(child, f"{{{ARCH_NS}}}sourceAnchor", {
                "x": str(conn["source_anchor"][0]), "y": str(conn["source_anchor"][1]),
            })
            ET.SubElement(child, f"{{{ARCH_NS}}}targetAnchor", {
                "x": str(conn["target_anchor"][0]), "y": str(conn["target_anchor"][1]),
            })

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    return tree


# SVG rendering ---------------------------------------------------------------

def esc(value: str) -> str:
    return html.escape(value, quote=True)


def svg_text(x, y, text, size, fill=INK, weight="400", anchor="start", opacity=1.0, extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="{FONT_FAMILY}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" opacity="{opacity}" {extra}>'
        f'{esc(text)}</text>'
    )


def svg_arrow(x1, y1, x2, y2, color="#64748b", width=1.8, head=7):
    """Straight line with a simple triangular head at (x2, y2)."""
    dx, dy = x2 - x1, y2 - y1
    length = max((dx * dx + dy * dy) ** 0.5, 1e-6)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    bx, by = x2 - ux * head, y2 - uy * head
    p1 = (bx + px * head * 0.55, by + py * head * 0.55)
    p2 = (bx - px * head * 0.55, by - py * head * 0.55)
    line_end_x, line_end_y = x2 - ux * (head - 1), y2 - uy * (head - 1)
    return (
        f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{line_end_x:.1f}" y2="{line_end_y:.1f}" '
        f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
        f'<polygon points="{x2:.1f},{y2:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>'
    )


def pill_width(text, font_size, pad=10):
    return max(30, len(text) * font_size * 0.61 + pad)


def render_svg() -> str:
    out = []
    add = out.append
    add('<?xml version="1.0" encoding="UTF-8"?>')
    add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="archimate-title archimate-desc">')
    add('<title id="archimate-title">Ferrium Composable Logistics Platform — Target Architecture 2028 (ArchiMate 3.2)</title>')
    add('<desc id="archimate-desc">Vista ArchiMate semplificata: strategy e motivation, business, application con 8 servizi di dominio, '
        'technology Azure EU e implementation/migration con tre wave e plateau Q4 2028.</desc>')

    # Background + header
    add(f'<rect x="0" y="0" width="{W}" height="{H}" fill="{CANVAS_BG}"/>')
    add(svg_text(30, 30, "Ferrium Composable Logistics Platform — Target Architecture 2028", 21, INK, "700"))
    add(svg_text(30, 49, "Da FREIGHT-ONE a piattaforma API-first, event-driven, data-driven e AI-governata · scenario illustrativo Ferrium Logistics S.p.A.", 10.5, INK_SOFT))
    add(svg_text(1652, 29, "Azure EU · Italy North (primaria) — Sweden Central (DR)", 10.5, INK, "600", "end"))
    add(svg_text(1652, 48, "ArchiMate 3.2 · Fonte: diagrams/archimate-model.archimate · 20 capability · 8 servizi di dominio", 9.2, INK_SOFT, "400", "end"))

    # Bands
    label_cx = BAND_X + LABEL_W / 2
    for band in BANDS:
        y, h = band["y"], band["h"]
        add(f'<rect x="{BAND_X}" y="{y}" width="{BAND_W}" height="{h}" rx="12" fill="{band["bg"]}" stroke="{band["border"]}" stroke-width="1.4"/>')
        add(f'<rect x="{BAND_X}" y="{y}" width="{LABEL_W}" height="{h}" rx="12" fill="{band["color"]}"/>')
        add(f'<rect x="{BAND_X + LABEL_W - 14}" y="{y}" width="14" height="{h}" fill="{band["color"]}"/>')
        lines = band["label"]
        size = 11.6 if max(len(line) for line in lines) <= 13 else 10.2
        line_h = 15
        start_y = y + h / 2 - (len(lines) - 1) * line_h / 2 + size * 0.34
        for i, line in enumerate(lines):
            add(svg_text(label_cx, round(start_y + i * line_h, 1), line, size, "#ffffff", "700", "middle"))

    # Flow chevrons in the gaps between band labels
    for a, b in zip(BANDS, BANDS[1:]):
        y1 = a["y"] + a["h"] + 2
        y2 = b["y"] - 2
        add(svg_arrow(BAND_X + LABEL_W / 2, y1, BAND_X + LABEL_W / 2, y2, "#64748b", 1.8, 6))

    # Section captions inside application band
    cap_x = CONTENT_X
    add(svg_text(cap_x, 405, "EXPERIENCE CHANNELS", 8.8, "#1e40af", "700"))
    add(svg_text(cap_x, 484, "DOMAIN SERVICES S1–S8 · BOUNDED CONTEXT, UNICO OWNER DEL DATO, TIER 0/1", 8.8, "#1e40af", "700"))
    add(svg_text(cap_x, 636, "SHARED PLATFORM · API-FIRST, EVENTI, DATI E AI GOVERNATI", 8.8, "#3730a3", "700"))

    # Connectors: platform -> technology column-aligned
    node_by_id = {n["id"]: n for n in NODES}
    for platform_id, tech_id, color in PLATFORM_TECH_LINKS:
        p = node_by_id[platform_id]
        t = node_by_id[tech_id]
        cx = p["x"] + p["w"] / 2
        add(svg_arrow(round(cx, 1), p["y"] + p["h"], round(cx, 1), t["y"] - 1, "#64748b", 1.8, 7))

    # Wave arrows between implementation cards
    for i in range(3):
        left = node_by_id[WAVE_NODE_IDS[i]]
        right = node_by_id[WAVE_NODE_IDS[i + 1]]
        cy = left["y"] + left["h"] / 2
        add(svg_arrow(left["x"] + left["w"] + 1, cy, right["x"] - 1, cy, "#b45309", 2.0, 7))

    # Implementation footer
    add(f'<line x1="{CONTENT_X}" y1="1176" x2="1632" y2="1176" stroke="#fcd34d" stroke-width="1.2"/>')
    add(svg_text(CONTENT_X, 1198,
                 "Exit criteria: decommissioning verificato · run-rate misurato da FinOps · SLO Tier 0 rispettati · riconciliazione billing <0,1% · nessun dual-write",
                 8.9, "#78350f", "600"))

    # Nodes
    for n in NODES:
        x, y, w, h, kind = n["x"], n["y"], n["w"], n["h"], n["kind"]
        st = KIND_STYLE[kind]
        add(f'<rect x="{x + 2}" y="{y + 3}" width="{w}" height="{h}" rx="9" fill="#0f172a" opacity="0.07"/>')
        add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{st["fill"]}" stroke="{st["border"]}" stroke-width="1.3"/>')
        add(f'<rect x="{x + 1}" y="{y + 9}" width="4" height="{h - 18}" rx="2" fill="{st["accent"]}"/>')

        padding = 12
        if n.get("tag"):
            tag = n["tag"]
            tw = pill_width(tag, 8.2, 10)
            add(f'<rect x="{x + padding}" y="{y + 11}" width="{tw:.1f}" height="16" rx="8" fill="{st["accent"]}"/>')
            add(svg_text(round(x + padding + tw / 2, 1), y + 22.2, tag, 8.2, "#ffffff", "700", "middle"))
        if n.get("badge"):
            badge = n["badge"]
            bw = 30
            bx = x + w - padding - bw
            badge_color = "#b91c1c" if n.get("badge_tier") == 0 else "#334155"
            add(f'<rect x="{bx}" y="{y + 11}" width="{bw}" height="16" rx="8" fill="{badge_color}"/>')
            add(svg_text(round(bx + bw / 2, 1), y + 22.2, badge, 8.2, "#ffffff", "700", "middle"))

        title_size = n.get("title_size", 11.4)
        sub_size = n.get("sub_size", 9.1)
        title_lines = n.get("title_lines", [n["title"]])
        sub_lines = n.get("sub_lines", [])

        if kind == "capability":
            title_y = y + 44
            title_lh = 14
        elif kind in ("wave", "plateau"):
            title_y = y + 45
            title_lh = 14.5
        elif kind == "technology":
            title_y = y + 25
            title_lh = 15
        elif kind == "platform":
            title_y = y + 24
            title_lh = 14.5
        elif kind == "outcome" or kind == "motivation":
            title_y = y + 24
            title_lh = 15
        else:
            title_y = y + 22
            title_lh = 14

        for i, line in enumerate(title_lines):
            add(svg_text(x + padding, round(title_y + i * title_lh, 1), line, title_size, INK, "700"))

        if sub_lines:
            if kind in ("wave", "plateau"):
                sub_y = title_y + len(title_lines) * title_lh + 6
                sub_lh = 15.6
            elif kind == "technology":
                sub_y = title_y + len(title_lines) * title_lh + 7
                sub_lh = 16.4
            elif kind == "platform":
                sub_y = title_y + len(title_lines) * title_lh + 3
                sub_lh = 15.5
            elif kind == "outcome" or kind == "motivation":
                sub_y = title_y + len(title_lines) * title_lh + 3
                sub_lh = 14.5
            else:
                sub_y = title_y + len(title_lines) * title_lh + 4
                sub_lh = 14.5
            for i, line in enumerate(sub_lines):
                add(svg_text(x + padding, round(sub_y + i * sub_lh, 1), line, sub_size, INK_SOFT, "400"))

    add("</svg>")
    return "\n".join(out) + "\n"


def write_outputs(output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "archimate-model.archimate"
    svg_path = output_dir / "archimate-model.svg"
    tree = build_archimate_xml()
    tree.write(model_path, encoding="utf-8", xml_declaration=True)
    # ElementTree writes single-quoted XML declaration; normalise to double quotes for readability.
    text = model_path.read_text(encoding="utf-8")
    text = text.replace("<?xml version='1.0' encoding='utf-8'?>", '<?xml version="1.0" encoding="UTF-8"?>', 1)
    model_path.write_text(text.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    svg_path.write_text(render_svg().replace("\r\n", "\n"), encoding="utf-8", newline="\n")
    return model_path, svg_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR,
                        help="Directory for archimate-model.archimate and archimate-model.svg")
    args = parser.parse_args()
    model_path, svg_path = write_outputs(args.output_dir)
    print(f"Wrote {model_path}")
    print(f"Wrote {svg_path}")
    print(f"ArchiMate model: {len(MODEL_ELEMENTS)} elements, {len(MODEL_RELATIONS)} relationships, "
          f"2 views; main view: {len(VIEW_MAIN['objects'])} objects, {len(VIEW_MAIN['connections'])} connections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
