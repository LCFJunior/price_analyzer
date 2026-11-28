import re

from entities.product import Product
from entities.product_profile import (
    ProductProfile,
)
from services.classifiers.text_utils import (
    ClassifierTextUtils,
)


class SSDClassifier:
    """
    Classificador de SSDs.

    Identifica:

    - marca;
    - modelo;
    - capacidade;
    - interface;
    - geração PCIe;
    - SSD interno / externo;
    - form factor;
    - confiança da identidade;
    - BROAD / TIER / STRICT.

    Também evita que velocidades como:

        500MB
        560MB
        3500MB/s
        7400MB/s

    sejam interpretadas como modelos.
    """

    # ==========================================================
    # MARCAS
    # ==========================================================

    KNOWN_BRANDS = (
        ("western digital", "WESTERN DIGITAL"),
        ("wd black", "WD"),
        ("wd green", "WD"),
        ("wd blue", "WD"),

        ("kingston", "KINGSTON"),
        ("samsung", "SAMSUNG"),
        ("crucial", "CRUCIAL"),
        ("sandisk", "SANDISK"),
        ("adata", "ADATA"),
        ("xpg", "XPG"),
        ("lexar", "LEXAR"),
        ("corsair", "CORSAIR"),
        ("seagate", "SEAGATE"),
        ("teamgroup", "TEAMGROUP"),
        ("team group", "TEAMGROUP"),
        ("pny", "PNY"),
        ("patriot", "PATRIOT"),
        ("netac", "NETAC"),
        ("hiksemi", "HIKSEMI"),
        ("hikvision", "HIKVISION"),
        ("kingspec", "KINGSPEC"),

        ("mancer", "MANCER"),
        ("rise mode", "RISE MODE"),

        # Marcas encontradas nas coletas reais.
        ("redragon", "REDRAGON"),
        ("knup", "KNUP"),
        ("goldenfir", "GOLDENFIR"),
        ("pholex", "PHOLEX"),
        ("prodrive", "PRODRIVE"),
        ("umemory", "UMEMORY"),
    )

    BRAND_TERMS_TO_REMOVE = tuple(
        item[0]
        for item in KNOWN_BRANDS
    )

    # ==========================================================
    # PALAVRAS GENÉRICAS
    # ==========================================================

    GENERIC_WORDS = {
        "ssd",
        "hd",
        "disco",
        "rigido",
        "estado",
        "solido",
        "interno",
        "externo",
        "armazenamento",
        "drive",
        "unidade",

        "para",
        "desktop",
        "notebook",
        "computador",
        "pc",
        "ps5",
        "playstation",
        "console",
        "compatível",
        "compativel",

        "novo",
        "nova",
        "original",
        "gamer",

        "alta",
        "velocidade",
        "rapido",
        "rapida",

        "modelo",
        "cor",
        "negro",
        "preto",
        "cinza",
        "escuro",

        "leitura",
        "gravacao",
        "escrita",
        "sequencial",

        "ate",
        "com",
        "de",
        "e",

        "interface",
        "portatil",
    }

    INTERFACE_WORDS = {
        "nvme",
        "sata",
        "pcie",
        "pci",
        "express",
        "usb",
    }

    MODEL_SUFFIXES = {
        "pro",
        "plus",
        "evo",
        "qvo",
        "max",
        "elite",
        "premium",
        "ultra",
    }

    # ==========================================================
    # REGEX
    # ==========================================================

    CAPACITY_PATTERN = re.compile(
        r"\b"
        r"(\d+(?:[\.,]\d+)?)"
        r"\s*"
        r"(tb|gb)"
        r"\b"
    )

    PCIE_PATTERN = re.compile(
        r"\b"
        r"(?:pcie|pci\s*e|pci express)"
        r"\s*"
        r"(?:gen\s*)?"
        r"([345])"
        r"(?:[\.,]0)?"
        r"\b"
    )

    ALPHA_NUMERIC_PATTERN = re.compile(
        r"^(?=.*[a-z])(?=.*\d)"
        r"[a-z0-9\-]+$"
    )

    # ==========================================================
    # MODELOS CONHECIDOS
    # ==========================================================

    KNOWN_MODEL_PATTERNS = (
        # Kingston
        (
            r"\bnv3\b",
            "NV3",
        ),
        (
            r"\ba400\b",
            "A400",
        ),
        (
            r"\bsa400s37(?:[/\-]?\d+g)?\b",
            "A400",
        ),

        # Samsung
        (
            r"\b9100\s*pro\b",
            "9100 PRO",
        ),
        (
            r"\b990\s*pro\b",
            "990 PRO",
        ),
        (
            r"\b980\s*pro\b",
            "980 PRO",
        ),
        (
            r"\b970\s*evo\s*plus\b",
            "970 EVO PLUS",
        ),

        # Western Digital
        (
            r"\bsn850x\b",
            "SN850X",
        ),
        (
            r"\bsn8100\b",
            "SN8100",
        ),

        # Crucial
        (
            r"\bp3\s*plus\b",
            "P3 PLUS",
        ),
        (
            r"\bp3\b",
            "P3",
        ),
        (
            r"\bt705\b",
            "T705",
        ),
        (
            r"\bbx500\b",
            "BX500",
        ),

        # Lexar
        (
            r"\bnm790\b",
            "NM790",
        ),

        # ADATA
        (
            r"\blegend\s*800\b",
            "LEGEND 800",
        ),

        # SanDisk
        (
            r"\bsdssde30(?:[-\s][a-z0-9]+)?\b",
            "SDSSDE30",
        ),
    )

    # ==========================================================
    # API
    # ==========================================================

    def can_classify(
        self,
        product: Product,
    ) -> bool:
        normalized_title = (
            ClassifierTextUtils.normalize(
                product.title
            )
        )

        capacity = (
            self._extract_capacity(
                normalized_title
            )
        )

        if capacity is None:
            capacity = (
                self._extract_capacity_from_sku(
                    normalized_title
                )
            )

        if capacity is None:
            return False

        if re.search(
            r"\bssd\b",
            normalized_title,
        ):
            return True

        # SKUs que possuem "ssd" embutido.
        if re.search(
            r"\b"
            r"[a-z0-9\-]*ssd[a-z0-9\-]*"
            r"\b",
            normalized_title,
        ):
            return True

        return False

    def classify(
        self,
        product: Product,
    ) -> ProductProfile:
        normalized_title = (
            ClassifierTextUtils.normalize(
                product.title
            )
        )

        brand = (
            self._extract_brand(
                normalized_title
            )
        )

        capacity_data = (
            self._extract_capacity(
                normalized_title
            )
        )

        if capacity_data is None:
            capacity_data = (
                self._extract_capacity_from_sku(
                    normalized_title
                )
            )

        capacity_gb = None
        capacity_label = None

        if capacity_data is not None:
            (
                capacity_gb,
                capacity_label,
            ) = capacity_data

        external = (
            self._extract_external(
                normalized_title
            )
        )

        model = (
            self._extract_model(
                normalized_title=normalized_title,
            )
        )

        interface = (
            self._extract_interface(
                normalized_title
            )
        )

        pcie_generation = (
            self._extract_pcie_generation(
                normalized_title
            )
        )

        form_factor = (
            self._extract_form_factor(
                normalized_title
            )
        )

        (
            interface,
            pcie_generation,
            external,
            form_factor,
        ) = self._apply_known_model_specs(
            model=model,
            interface=interface,
            pcie_generation=pcie_generation,
            external=external,
            form_factor=form_factor,
        )

        broad_key = (
            self._build_broad_key(
                external=external,
                interface=interface,
                capacity_label=capacity_label,
            )
        )

        tier_key = (
            self._build_tier_key(
                external=external,
                interface=interface,
                pcie_generation=pcie_generation,
                capacity_label=capacity_label,
            )
        )

        strict_key = (
            self._build_strict_key(
                brand=brand,
                model=model,
                capacity_label=capacity_label,
                interface=interface,
                external=external,
            )
        )

        identity_confidence = (
            self._get_identity_confidence(
                brand=brand,
                model=model,
                interface=interface,
            )
        )

        return ProductProfile(
            product_id=product.id,
            brand=brand,
            model=model,
            memory_gb=None,
            variant=None,
            broad_key=broad_key,
            tier_key=tier_key,
            strict_key=strict_key,
            category="ssd",
            attributes={
                "capacity_gb": capacity_gb,
                "capacity_label": capacity_label,
                "interface": interface,
                "pcie_generation": (
                    pcie_generation
                ),
                "external": external,
                "form_factor": form_factor,
                "identity_confidence": (
                    identity_confidence
                ),
            },
        )

    # ==========================================================
    # MARCA
    # ==========================================================

    def _extract_brand(
        self,
        normalized_title: str,
    ) -> str | None:
        for (
            search_term,
            brand,
        ) in self.KNOWN_BRANDS:
            if re.search(
                rf"\b"
                rf"{re.escape(search_term)}"
                rf"\b",
                normalized_title,
            ):
                return brand

        return None

    # ==========================================================
    # CAPACIDADE
    # ==========================================================

    def _extract_capacity(
        self,
        normalized_title: str,
    ) -> tuple[int, str] | None:
        match = (
            self.CAPACITY_PATTERN.search(
                normalized_title
            )
        )

        if match is None:
            return None

        raw_value = (
            match.group(1)
            .replace(
                ",",
                ".",
            )
        )

        unit = (
            match.group(2)
        )

        try:
            numeric_value = float(
                raw_value
            )
        except ValueError:
            return None

        if unit == "tb":
            capacity_gb = int(
                numeric_value * 1000
            )

            if numeric_value.is_integer():
                capacity_label = (
                    f"{int(numeric_value)}tb"
                )
            else:
                capacity_label = (
                    str(
                        numeric_value
                    )
                    .replace(
                        ".",
                        "_",
                    )
                    + "tb"
                )

        else:
            capacity_gb = int(
                numeric_value
            )

            capacity_label = (
                f"{capacity_gb}gb"
            )

        if (
            capacity_gb < 64
            or capacity_gb > 16000
        ):
            return None

        return (
            capacity_gb,
            capacity_label,
        )

    # ==========================================================
    # CAPACIDADE EMBUTIDA NO SKU
    # ==========================================================

    @staticmethod
    def _extract_capacity_from_sku(
        normalized_title: str,
    ) -> tuple[int, str] | None:
        patterns = (
            # Kingston SA400S37480G
            re.compile(
                r"\b"
                r"sa400s37"
                r"(?:[/\-])?"
                r"(120|240|480|960)"
                r"g"
                r"\b"
            ),

            # KNUP KP-SS128
            re.compile(
                r"\b"
                r"kp[\-\s]*ss"
                r"(120|128|240|256|480|512|960)"
                r"\b"
            ),
        )

        for pattern in patterns:
            match = pattern.search(
                normalized_title
            )

            if match is None:
                continue

            capacity_gb = int(
                match.group(1)
            )

            return (
                capacity_gb,
                f"{capacity_gb}gb",
            )

        return None

    # ==========================================================
    # INTERNO / EXTERNO
    # ==========================================================

    @staticmethod
    def _extract_external(
        normalized_title: str,
    ) -> bool:
        if re.search(
            r"\bexterno\b",
            normalized_title,
        ):
            return True

        if (
            re.search(
                r"\bportatil\b",
                normalized_title,
            )
            and re.search(
                r"\busb\b",
                normalized_title,
            )
        ):
            return True

        return False

    # ==========================================================
    # INTERFACE
    # ==========================================================

    @staticmethod
    def _extract_interface(
        normalized_title: str,
    ) -> str | None:
        # SATA primeiro porque existem SSDs M.2 SATA.
        if re.search(
            r"\bsata\b",
            normalized_title,
        ):
            return "sata"

        if re.search(
            r"\bnvme\b",
            normalized_title,
        ):
            return "nvme"

        if re.search(
            r"\bpcie\b",
            normalized_title,
        ):
            return "nvme"

        if re.search(
            r"\bpci\s*e\b",
            normalized_title,
        ):
            return "nvme"

        if re.search(
            r"\busb\b",
            normalized_title,
        ):
            return "usb"

        return None

    # ==========================================================
    # PCIe
    # ==========================================================

    def _extract_pcie_generation(
        self,
        normalized_title: str,
    ) -> str | None:
        if re.search(
            r"\b"
            r"(?:pcie\s*)?"
            r"gen\s*5"
            r"(?:x4)?"
            r"\b",
            normalized_title,
        ):
            return "5.0"

        if re.search(
            r"\b"
            r"(?:pcie\s*)?"
            r"gen\s*4"
            r"(?:x4)?"
            r"\b",
            normalized_title,
        ):
            return "4.0"

        if re.search(
            r"\b"
            r"(?:pcie\s*)?"
            r"gen\s*3"
            r"(?:x4)?"
            r"\b",
            normalized_title,
        ):
            return "3.0"

        match = (
            self.PCIE_PATTERN.search(
                normalized_title
            )
        )

        if match is not None:
            return (
                f"{match.group(1)}.0"
            )

        return None

    # ==========================================================
    # FORM FACTOR
    # ==========================================================

    @staticmethod
    def _extract_form_factor(
        normalized_title: str,
    ) -> str | None:
        if re.search(
            r"\bm[\s\.\-]?2\b",
            normalized_title,
        ):
            return "m2"

        if re.search(
            r"\b22(?:30|42|60|80)\b",
            normalized_title,
        ):
            return "m2"

        if re.search(
            r"\b2[\.,]5\b",
            normalized_title,
        ):
            return "2.5"

        return None

    # ==========================================================
    # ESPECIFICAÇÕES CONHECIDAS
    # ==========================================================

    @staticmethod
    def _apply_known_model_specs(
        *,
        model: str | None,
        interface: str | None,
        pcie_generation: str | None,
        external: bool,
        form_factor: str | None,
    ) -> tuple[
        str | None,
        str | None,
        bool,
        str | None,
    ]:
        if model is None:
            return (
                interface,
                pcie_generation,
                external,
                form_factor,
            )

        known_specs = {
            "NV3": {
                "interface": "nvme",
                "pcie_generation": "4.0",
                "external": False,
                "form_factor": "m2",
            },

            "SN850X": {
                "interface": "nvme",
                "pcie_generation": "4.0",
                "external": False,
                "form_factor": "m2",
            },

            "990 PRO": {
                "interface": "nvme",
                "pcie_generation": "4.0",
                "external": False,
                "form_factor": "m2",
            },

            "9100 PRO": {
                "interface": "nvme",
                "pcie_generation": "5.0",
                "external": False,
                "form_factor": "m2",
            },

            "P3 PLUS": {
                "interface": "nvme",
                "pcie_generation": "4.0",
                "external": False,
                "form_factor": "m2",
            },

            "NM790": {
                "interface": "nvme",
                "pcie_generation": "4.0",
                "external": False,
                "form_factor": "m2",
            },

            "A400": {
                "interface": "sata",
                "pcie_generation": None,
                "external": False,
                "form_factor": "2.5",
            },

            "SDSSDE30": {
                "interface": "usb",
                "pcie_generation": None,
                "external": True,
                "form_factor": None,
            },
        }

        specs = known_specs.get(
            model
        )

        if specs is None:
            return (
                interface,
                pcie_generation,
                external,
                form_factor,
            )

        if interface is None:
            interface = (
                specs["interface"]
            )

        if pcie_generation is None:
            pcie_generation = (
                specs["pcie_generation"]
            )

        if specs["external"]:
            external = True

        if form_factor is None:
            form_factor = (
                specs["form_factor"]
            )

        return (
            interface,
            pcie_generation,
            external,
            form_factor,
        )

    # ==========================================================
    # MODELO
    # ==========================================================

    def _extract_model(
        self,
        *,
        normalized_title: str,
    ) -> str | None:
        # 1. Modelos conhecidos.
        for (
            pattern,
            model,
        ) in self.KNOWN_MODEL_PATTERNS:
            if re.search(
                pattern,
                normalized_title,
            ):
                return model

        # 2. SKUs estruturados.
        structured_patterns = (
            # KNUP KP-SS128
            (
                r"\b"
                r"(kp[\-\s]*ss\d{2,4})"
                r"\b"
            ),

            # Crucial CT1000P2SSD8
            (
                r"\b"
                r"(ct\d+[a-z0-9\-]*ssd\d*)"
                r"\b"
            ),

            # ProDrive PROSATA301/240G
            (
                r"\b"
                r"(prosata\d+)"
                r"(?:[/\-]\d+g)?"
                r"\b"
            ),

            # Goldenfir T650 / T800
            (
                r"\b"
                r"(t\d{3,4})"
                r"\b"
            ),
        )

        for pattern in (
            structured_patterns
        ):
            match = re.search(
                pattern,
                normalized_title,
            )

            if match is None:
                continue

            candidate = (
                match.group(1)
            )

            if not (
                self._is_invalid_model_token(
                    candidate
                )
            ):
                return (
                    candidate
                    .replace(
                        " ",
                        "-",
                    )
                    .upper()
                )

        # 3. Modelos compostos.
        model_patterns = (
            (
                r"\b"
                r"(\d{3,4})"
                r"\s+"
                r"(pro|evo|qvo)"
                r"\b"
            ),
            (
                r"\b"
                r"([a-z]\d+)"
                r"\s+"
                r"(plus|pro|max)"
                r"\b"
            ),
            (
                r"\b"
                r"(legend)"
                r"\s+"
                r"(\d{3,4})"
                r"\b"
            ),
        )

        for pattern in (
            model_patterns
        ):
            match = re.search(
                pattern,
                normalized_title,
            )

            if match is not None:
                return (
                    " ".join(
                        match.groups()
                    )
                    .upper()
                )

        # 4. Tokens contendo SSD.
        embedded_model_match = re.search(
            r"\b"
            r"([a-z0-9\-]*ssd[a-z0-9\-]*)"
            r"\b",
            normalized_title,
        )

        if embedded_model_match:
            embedded_model = (
                embedded_model_match.group(1)
            )

            if (
                embedded_model != "ssd"
                and not self._is_invalid_model_token(
                    embedded_model
                )
            ):
                return (
                    embedded_model.upper()
                )

        # 5. Limpeza do título.
        working_title = (
            normalized_title
        )

        for brand_term in (
            self.BRAND_TERMS_TO_REMOVE
        ):
            working_title = re.sub(
                rf"\b"
                rf"{re.escape(brand_term)}"
                rf"\b",
                " ",
                working_title,
            )

        working_title = (
            self.CAPACITY_PATTERN.sub(
                " ",
                working_title,
            )
        )

        cleanup_patterns = (
            r"\bssd\b",
            r"\bm[\s\-\.]?2\b",
            r"\bnvme\b",

            r"\bsata"
            r"(?:\s*iii|\s*ii|\s*i)?"
            r"\b",

            r"\bpcie\b",
            r"\bpci\s*e\b",
            r"\bpci\s+express\b",

            r"\bgen\s*[345]"
            r"(?:x4)?"
            r"\b",

            r"\b[345]"
            r"(?:[\.,]0)?"
            r"x4\b",

            r"\bx4\b",

            r"\b2[\.,]5\b",

            r"\b2280\b",
            r"\b2260\b",
            r"\b2242\b",
            r"\b2230\b",
        )

        for pattern in (
            cleanup_patterns
        ):
            working_title = re.sub(
                pattern,
                " ",
                working_title,
            )

        # 6. Remove velocidades.
        speed_patterns = (
            r"\b"
            r"\d+(?:[\.,]\d+)?"
            r"\s*"
            r"(?:mb|mbs|mbps)"
            r"(?:/s)?"
            r"\b",

            r"\b"
            r"\d+(?:[\.,]\d+)?"
            r"\s*"
            r"(?:gbs|gbps)"
            r"(?:/s)?"
            r"\b",
        )

        for pattern in (
            speed_patterns
        ):
            working_title = re.sub(
                pattern,
                " ",
                working_title,
            )

        working_title = re.sub(
            r"\s+",
            " ",
            working_title,
        ).strip()

        valid_tokens: list[str] = []

        for token in (
            working_title.split()
        ):
            token = (
                token.strip(
                    "-_"
                )
            )

            if not token:
                continue

            if token in self.GENERIC_WORDS:
                continue

            if token in self.INTERFACE_WORDS:
                continue

            if self._is_invalid_model_token(
                token
            ):
                continue

            valid_tokens.append(
                token
            )

        # 7. Candidato alfanumérico.
        for index, token in enumerate(
            valid_tokens
        ):
            if not (
                self.ALPHA_NUMERIC_PATTERN.match(
                    token
                )
            ):
                continue

            if self._is_invalid_model_token(
                token
            ):
                continue

            model_parts = [
                token
            ]

            next_index = (
                index + 1
            )

            if (
                next_index
                < len(valid_tokens)
            ):
                next_token = (
                    valid_tokens[
                        next_index
                    ]
                )

                if (
                    next_token
                    in self.MODEL_SUFFIXES
                ):
                    model_parts.append(
                        next_token
                    )

            return (
                " ".join(
                    model_parts
                )
                .upper()
            )

        return None

    # ==========================================================
    # BLOQUEIO DE FALSO MODELO
    # ==========================================================

    @staticmethod
    def _is_invalid_model_token(
        token: str,
    ) -> bool:
        normalized_token = (
            token.lower()
            .strip(
                "-_"
            )
        )

        if not normalized_token:
            return True

        if normalized_token in {
            "ps5",
            "ps4",
            "xbox",
            "pc",
            "notebook",
        }:
            return True

        # Velocidades.
        if re.fullmatch(
            r"\d+(?:[\.,]\d+)?"
            r"(?:mb|mbs|mbps|gbs|gbps)",
            normalized_token,
        ):
            return True

        # Número puro.
        if re.fullmatch(
            r"\d+",
            normalized_token,
        ):
            return True

        # M2.
        if re.fullmatch(
            r"m2",
            normalized_token,
        ):
            return True

        # 2230 / 2242 / 2260 / 2280.
        if re.fullmatch(
            r"22(?:30|42|60|80)",
            normalized_token,
        ):
            return True

        # Gen4x4 etc.
        if re.fullmatch(
            r"gen[345]x4",
            normalized_token,
        ):
            return True

        if re.fullmatch(
            r"[345](?:0)?x4",
            normalized_token,
        ):
            return True

        if re.fullmatch(
            r"x\d+",
            normalized_token,
        ):
            return True

        return False

    # ==========================================================
    # CONFIANÇA
    # ==========================================================

    @staticmethod
    def _get_identity_confidence(
        *,
        brand: str | None,
        model: str | None,
        interface: str | None,
    ) -> str:
        if (
            brand is not None
            and model is not None
            and interface is not None
        ):
            return "alta"

        if (
            brand is not None
            and model is not None
        ):
            return "media"

        if brand is not None:
            return "baixa"

        return "muito_baixa"

    # ==========================================================
    # BROAD
    # ==========================================================

    @staticmethod
    def _build_broad_key(
        *,
        external: bool,
        interface: str | None,
        capacity_label: str | None,
    ) -> str | None:
        if capacity_label is None:
            return None

        location = (
            "externo"
            if external
            else "interno"
        )

        interface_key = (
            interface
            if interface is not None
            else "interface_desconhecida"
        )

        return (
            f"ssd_{location}_"
            f"{interface_key}_"
            f"{capacity_label}"
        )

    # ==========================================================
    # TIER
    # ==========================================================

    @staticmethod
    def _build_tier_key(
        *,
        external: bool,
        interface: str | None,
        pcie_generation: str | None,
        capacity_label: str | None,
    ) -> str | None:
        if (
            capacity_label is None
            or interface is None
        ):
            return None

        location = (
            "externo"
            if external
            else "interno"
        )

        parts = [
            "ssd",
            location,
            interface,
        ]

        if (
            interface == "nvme"
            and pcie_generation is not None
        ):
            generation_number = (
                pcie_generation
                .split(".")[0]
            )

            parts.append(
                f"gen{generation_number}"
            )

        elif interface in {
            "sata",
            "usb",
        }:
            pass

        else:
            return None

        parts.append(
            capacity_label
        )

        return "_".join(
            parts
        )

    # ==========================================================
    # STRICT
    # ==========================================================

    @staticmethod
    def _build_strict_key(
        *,
        brand: str | None,
        model: str | None,
        capacity_label: str | None,
        interface: str | None,
        external: bool,
    ) -> str | None:
        if (
            brand is None
            or model is None
            or capacity_label is None
        ):
            return None

        parts = [
            ClassifierTextUtils.slug(
                brand
            ),
            ClassifierTextUtils.slug(
                model
            ),
            capacity_label,
        ]

        if external:
            parts.append(
                "externo"
            )

        if interface is not None:
            parts.append(
                interface
            )

        return "_".join(
            parts
        )