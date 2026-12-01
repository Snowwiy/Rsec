"""Knowledge topics and review authority are independent of SFT taxonomy."""

import re

RULES = (
    (
        "api_security",
        "application_security",
        r"\bowasp api\b|\bapi security\b|\bseguridad de api\b",
    ),
    (
        "detection_engineering",
        "soc_detection",
        r"\bdetection.as.code\b|\bdetection engineering\b|\bsigma\b|\bsnort\b",
    ),
    (
        "digital_evidence",
        "dfir",
        r"\bevidence\b|\bevidencia\b|\bcustody\b|\bcustodia\b|\bhash chain\b",
    ),
    (
        "dfir",
        "dfir",
        r"\bforensic\b|\bforense\b|\btimestamps?\b|\binvestigation\b|\binvestigación\b",
    ),
    (
        "data_engineering",
        "soc_detection",
        r"\bcanonical.*event\b|\bevent model\b|\bocsf\b|\bevent schema\b|\bnormalización de eventos\b",
    ),
    (
        "network_security",
        "infrastructure_security",
        r"\bnmap\b|\bnetwork\b|\bredes\b|\bwireshark\b|\bssh\b",
    ),
    (
        "cloud_security",
        "infrastructure_security",
        r"\baws\b|\bamazon\b|\bcloudtrail\b|\bcloudformation\b|\bcloud security\b",
    ),
    ("iam", "cryptography_identity", r"\biam\b|\bidentity\b|\bidentidad\b|\boauth\b|\brbac\b"),
    ("incident_response", "dfir", r"\bincident response\b|\brespuesta a incidentes\b"),
    (
        "threat_intelligence",
        "soc_detection",
        r"\bthreat intelligence\b|\binteligencia de amenazas\b|\bgtg-\d+\b",
    ),
    ("threat_hunting", "soc_detection", r"\bthreat hunting\b|\bhunting\b|\bcaza de amenazas\b"),
    ("soc_operations", "soc_detection", r"\bsoc\b|\bsiem\b|\balert\b|\balerta\b"),
    (
        "application_security",
        "application_security",
        r"\bowasp\b|\bappsec\b|\bsecure coding\b|\bseguridad de aplicaciones\b",
    ),
    (
        "cryptography",
        "cryptography_identity",
        r"\bcryptography\b|\bcriptograf[ií]a\b|\btls\b|\bencryption\b",
    ),
    ("ai_security", "ai_security", r"\bprompt injection\b|\bseguridad de ia\b|\bai security\b"),
    ("governance", "grc", r"\bgrc\b|\bcompliance\b|\bgobernanza\b|\brisk register\b"),
    ("devsecops", "infrastructure_security", r"\bdevsecops\b|\bsbom\b|\bsecurity pipeline\b"),
    (
        "operating_systems",
        "infrastructure_security",
        r"\blinux\b|\bwindows\b|\bsistema operativo\b",
    ),
    (
        "software_engineering",
        "application_security",
        r"\berror handling\b|\bsoftware\b|\barchitecture\b|\btesting\b|\brefactor",
    ),
    (
        "programming",
        "application_security",
        r"\bpython\b|\bjavascript\b|\btypescript\b|\bprogramación\b|\bprogramming\b",
    ),
)
TOPICS = {topic: authority for topic, authority, _ in RULES} | {"technical_reference": "grc"}
LEGACY = {
    "appsec": "application_security",
    "soc": "soc_detection",
    "dfir": "dfir",
    "hardening": "infrastructure_security",
    "vulnerability": "vulnerability_management",
    "general_security": "grc",
    "software_engineering": "application_security",
}
PARENTS = {
    "digital_evidence": "dfir",
    "incident_response": "dfir",
    "threat_hunting": "soc_operations",
    "detection_engineering": "soc_operations",
    "threat_intelligence": "soc_operations",
    "api_security": "application_security",
    "programming": "software_engineering",
    "iam": "cloud_security",
    "devsecops": "software_engineering",
    "data_engineering": "software_engineering",
}


def suggest(title, legacy=None):
    matches = [topic for topic, _, pattern in RULES if re.search(pattern, title, re.I)]
    if not matches:
        declared = {
            "dfir": "dfir",
            "soc": "soc_operations",
            "appsec": "application_security",
            "ai_security": "ai_security",
            "software_engineering": "software_engineering",
        }.get(legacy)
        topic = declared or "technical_reference"
        authority = LEGACY.get(legacy, legacy) or "grc"
        return topic, authority, []
    topic = matches[0]
    return topic, TOPICS[topic], matches[1:4]
