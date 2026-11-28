from analyzers.peer_price_analyzer import (
    PeerPriceStatistics,
)

from database.repository import (
    PriceStatistics,
)

from entities.effective_price import (
    EffectivePrice,
)

from entities.opportunity import (
    Opportunity,
)

from entities.product import (
    Product,
)


class PriceAnalyzer:
    def __init__(
        self,
        notification_threshold: int = 70,
        minimum_history_observations: int = 3,
    ):
        self.notification_threshold = (
            notification_threshold
        )

        self.minimum_history_observations = (
            minimum_history_observations
        )

    def analyze(
        self,
        product: Product,
        statistics: PriceStatistics | None = None,
        peer_statistics: PeerPriceStatistics | None = None,
        effective_price: EffectivePrice | None = None,
    ) -> Opportunity:
        reasons: list[str] = []

        analysis_price = (
            self._get_analysis_price(
                product=product,
                effective_price=effective_price,
            )
        )

        historical_score = (
            self._analyze_historical_price(
                analysis_price=analysis_price,
                statistics=statistics,
                reasons=reasons,
            )
        )

        peer_score = (
            self._analyze_peer_price(
                analysis_price=analysis_price,
                peer_statistics=peer_statistics,
                reasons=reasons,
            )
        )

        commercial_score = (
            self._analyze_advertised_discount(
                product=product,
                reasons=reasons,
            )
        )

        effective_price_score = (
            self._analyze_effective_price(
                effective_price=effective_price,
                reasons=reasons,
            )
        )

        reliability_score = (
            self._analyze_reliability(
                product=product,
                reasons=reasons,
            )
        )

        data_score = (
            self._analyze_product_data(
                product=product,
                reasons=reasons,
            )
        )

        score = (
            historical_score
            + peer_score
            + commercial_score
            + effective_price_score
            + reliability_score
            + data_score
        )

        score = max(
            0,
            min(
                score,
                100,
            ),
        )

        opportunity_type, confidence = (
            self._classify_opportunity(
                analysis_price=analysis_price,
                statistics=statistics,
                peer_statistics=peer_statistics,
                score=score,
            )
        )

        return Opportunity(
            product=product,
            score=score,
            should_notify=(
                score
                >= self.notification_threshold
            ),
            reasons=reasons,
            opportunity_type=(
                opportunity_type
            ),
            confidence=confidence,
        )

    # ==========================================================
    # PREÇO USADO NA ANÁLISE
    # ==========================================================

    @staticmethod
    def _get_analysis_price(
        *,
        product: Product,
        effective_price: EffectivePrice | None,
    ) -> float | None:
        if (
            effective_price is not None
            and effective_price.final_price > 0
        ):
            return (
                effective_price.final_price
            )

        return product.price

    # ==========================================================
    # HISTÓRICO
    # ==========================================================

    def _analyze_historical_price(
        self,
        *,
        analysis_price: float | None,
        statistics: PriceStatistics | None,
        reasons: list[str],
    ) -> int:
        if (
            analysis_price is None
            or analysis_price <= 0
        ):
            return 0

        if statistics is None:
            reasons.append(
                "Produto ainda não possui "
                "histórico anterior"
            )

            return 0

        if (
            statistics.observations
            < self.minimum_history_observations
        ):
            reasons.append(
                "Histórico ainda insuficiente: "
                f"{statistics.observations}/"
                f"{self.minimum_history_observations} "
                "observações"
            )

            return 0

        median_drop = (
            self._calculate_drop_percentage(
                current_price=analysis_price,
                reference_price=(
                    statistics.median_price
                ),
            )
        )

        average_drop = (
            self._calculate_drop_percentage(
                current_price=analysis_price,
                reference_price=(
                    statistics.average_price
                ),
            )
        )

        minimum_drop = (
            self._calculate_drop_percentage(
                current_price=analysis_price,
                reference_price=(
                    statistics.minimum_price
                ),
            )
        )

        previous_drop = (
            self._calculate_drop_percentage(
                current_price=analysis_price,
                reference_price=(
                    statistics.previous_price
                ),
            )
        )

        score = (
            self._score_drop(
                drop=median_drop,
                label="mediana histórica",
                reasons=reasons,
                maximum_score=80,
            )
        )

        if (
            average_drop is not None
            and average_drop >= 15
        ):
            reasons.append(
                "Preço abaixo da média histórica: "
                f"{average_drop:.1f}%"
            )

            score += 5

        if (
            minimum_drop is not None
            and minimum_drop > 0
        ):
            reasons.append(
                "Novo menor preço observado: "
                f"{minimum_drop:.1f}% abaixo "
                "do mínimo anterior"
            )

            score += 10

        if (
            previous_drop is not None
            and previous_drop >= 10
        ):
            reasons.append(
                "Queda desde a última coleta: "
                f"{previous_drop:.1f}%"
            )

            score += 5

        return min(
            score,
            85,
        )

    # ==========================================================
    # PEERS
    # ==========================================================

    @staticmethod
    def _analyze_peer_price(
        *,
        analysis_price: float | None,
        peer_statistics: PeerPriceStatistics | None,
        reasons: list[str],
    ) -> int:
        if (
            analysis_price is None
            or analysis_price <= 0
            or peer_statistics is None
        ):
            return 0

        drop = (
            PriceAnalyzer
            ._calculate_drop_percentage(
                current_price=analysis_price,
                reference_price=(
                    peer_statistics.median_price
                ),
            )
        )

        if (
            drop is None
            or drop < 10
        ):
            return 0

        scope_label = (
            PriceAnalyzer
            ._get_peer_scope_label(
                peer_statistics
            )
        )

        if drop >= 60:
            reasons.append(
                "Preço extremamente abaixo "
                f"{scope_label}: "
                f"{drop:.1f}%"
            )

            return 80

        if drop >= 45:
            reasons.append(
                "Preço muito abaixo "
                f"{scope_label}: "
                f"{drop:.1f}%"
            )

            return 70

        if drop >= 35:
            reasons.append(
                "Preço fortemente abaixo "
                f"{scope_label}: "
                f"{drop:.1f}%"
            )

            return 55

        if drop >= 25:
            reasons.append(
                "Preço bem abaixo "
                f"{scope_label}: "
                f"{drop:.1f}%"
            )

            return 40

        if drop >= 15:
            reasons.append(
                "Preço abaixo "
                f"{scope_label}: "
                f"{drop:.1f}%"
            )

            return 20

        reasons.append(
            "Preço moderadamente abaixo "
            f"{scope_label}: "
            f"{drop:.1f}%"
        )

        return 8

    @staticmethod
    def _get_peer_scope_label(
        peer_statistics: PeerPriceStatistics,
    ) -> str:
        scope = (
            peer_statistics.comparison_scope
        )

        if (
            scope
            == "modelo_exato_nacional"
        ):
            return (
                "dos anúncios do mesmo modelo"
            )

        if (
            scope
            == "modelo_exato_internacional"
        ):
            return (
                "dos anúncios internacionais "
                "do mesmo modelo"
            )

        if (
            scope
            == "mesmo_tier_nacional"
        ):
            return (
                "dos produtos da mesma "
                "classe técnica"
            )

        if (
            scope
            == "mesmo_tier_internacional"
        ):
            return (
                "dos produtos internacionais "
                "da mesma classe técnica"
            )

        if (
            scope
            == "grupo_geral_nacional"
        ):
            return (
                "dos produtos do mesmo "
                "grupo geral"
            )

        if (
            scope
            == "grupo_geral_internacional"
        ):
            return (
                "dos produtos internacionais "
                "do mesmo grupo geral"
            )

        if scope == "mesma_marca":
            return (
                "dos anúncios da mesma marca"
            )

        return (
            "dos anúncios equivalentes"
        )

    # ==========================================================
    # SCORE DE QUEDA
    # ==========================================================

    @staticmethod
    def _score_drop(
        drop: float | None,
        label: str,
        reasons: list[str],
        maximum_score: int,
    ) -> int:
        if drop is None:
            return 0

        if drop >= 60:
            reasons.append(
                "Preço extremamente abaixo "
                f"da {label}: "
                f"{drop:.1f}%"
            )

            return min(
                80,
                maximum_score,
            )

        if drop >= 45:
            reasons.append(
                "Preço muito abaixo da "
                f"{label}: "
                f"{drop:.1f}%"
            )

            return min(
                70,
                maximum_score,
            )

        if drop >= 35:
            reasons.append(
                "Preço fortemente abaixo "
                f"da {label}: "
                f"{drop:.1f}%"
            )

            return min(
                60,
                maximum_score,
            )

        if drop >= 25:
            reasons.append(
                "Preço bem abaixo da "
                f"{label}: "
                f"{drop:.1f}%"
            )

            return min(
                50,
                maximum_score,
            )

        if drop >= 15:
            reasons.append(
                "Preço abaixo da "
                f"{label}: "
                f"{drop:.1f}%"
            )

            return min(
                35,
                maximum_score,
            )

        if drop >= 8:
            reasons.append(
                "Queda moderada contra "
                f"a {label}: "
                f"{drop:.1f}%"
            )

            return min(
                20,
                maximum_score,
            )

        return 0

    # ==========================================================
    # DESCONTO ANUNCIADO
    # ==========================================================

    @staticmethod
    def _analyze_advertised_discount(
        *,
        product: Product,
        reasons: list[str],
    ) -> int:
        discount = (
            PriceAnalyzer
            ._calculate_drop_percentage(
                current_price=product.price,
                reference_price=(
                    product.old_price
                ),
            )
        )

        if discount is None:
            return 0

        if discount >= 60:
            reasons.append(
                "Desconto anunciado muito "
                f"elevado: {discount:.1f}%"
            )

            return 10

        if discount >= 40:
            reasons.append(
                "Desconto anunciado elevado: "
                f"{discount:.1f}%"
            )

            return 7

        if discount >= 25:
            reasons.append(
                "Bom desconto anunciado: "
                f"{discount:.1f}%"
            )

            return 4

        return 0

    # ==========================================================
    # PREÇO EFETIVO / CUPOM
    # ==========================================================

    @staticmethod
    def _analyze_effective_price(
        *,
        effective_price: EffectivePrice | None,
        reasons: list[str],
    ) -> int:
        if effective_price is None:
            return 0

        score = 0

        if (
            effective_price.has_confirmed_coupon
        ):
            reasons.append(
                "Cupom confirmado aplicado"
            )

            coupon_percentage = (
                PriceAnalyzer
                ._calculate_discount_percentage(
                    discount=(
                        effective_price
                        .coupon_discount
                    ),
                    reference_price=(
                        effective_price
                        .listed_price
                    ),
                )
            )

            if coupon_percentage >= 20:
                score += 7

            elif coupon_percentage >= 10:
                score += 5

            elif coupon_percentage >= 5:
                score += 3

            reasons.append(
                "Economia com cupom: "
                f"R$ "
                f"{effective_price.coupon_discount:.2f}"
            )

            if effective_price.coupon_code:
                reasons.append(
                    "Cupom: "
                    f"{effective_price.coupon_code}"
                )

        if (
            effective_price.payment_discount
            > 0
        ):
            reasons.append(
                "Desconto adicional por "
                "forma de pagamento: "
                f"R$ "
                f"{effective_price.payment_discount:.2f}"
            )

            score += 2

        if (
            effective_price.shipping_cost
            > 0
        ):
            reasons.append(
                "Frete considerado no preço "
                "efetivo: "
                f"R$ "
                f"{effective_price.shipping_cost:.2f}"
            )

        if (
            effective_price.final_price
            < effective_price.listed_price
        ):
            reasons.append(
                "Preço efetivo final: "
                f"R$ "
                f"{effective_price.final_price:.2f}"
            )

        return min(
            score,
            9,
        )

    # ==========================================================
    # CONFIABILIDADE COMERCIAL
    # ==========================================================

    @staticmethod
    def _analyze_reliability(
        *,
        product: Product,
        reasons: list[str],
    ) -> int:
        score = 0

        if product.official_store:
            reasons.append(
                "Produto vendido por loja oficial"
            )

            score += 5

        if product.full:
            reasons.append(
                "Produto enviado pelo FULL"
            )

            score += 3

        if product.shipping:
            shipping = (
                product.shipping.lower()
            )

            if (
                "grátis" in shipping
                or "gratis" in shipping
            ):
                reasons.append(
                    "Frete grátis"
                )

                score += 2

        return score

    # ==========================================================
    # QUALIDADE DOS DADOS
    # ==========================================================

    @staticmethod
    def _analyze_product_data(
        *,
        product: Product,
        reasons: list[str],
    ) -> int:
        penalty = 0

        if (
            product.price is None
            or product.price <= 0
        ):
            reasons.append(
                "Produto sem preço válido"
            )

            penalty -= 50

        if not product.id:
            reasons.append(
                "Produto sem identificador válido"
            )

            penalty -= 10

        if not product.link:
            reasons.append(
                "Produto sem link válido"
            )

            penalty -= 20

        return penalty

    # ==========================================================
    # CLASSIFICAÇÃO DA OPORTUNIDADE
    # ==========================================================

    def _classify_opportunity(
        self,
        *,
        analysis_price: float | None,
        statistics: PriceStatistics | None,
        peer_statistics: PeerPriceStatistics | None,
        score: int,
    ) -> tuple[str, str]:
        historical_drop = None
        peer_drop = None

        if (
            analysis_price is not None
            and statistics is not None
            and statistics.observations
            >= self.minimum_history_observations
        ):
            historical_drop = (
                self._calculate_drop_percentage(
                    current_price=analysis_price,
                    reference_price=(
                        statistics.median_price
                    ),
                )
            )

        if (
            analysis_price is not None
            and peer_statistics is not None
        ):
            peer_drop = (
                self._calculate_drop_percentage(
                    current_price=analysis_price,
                    reference_price=(
                        peer_statistics.median_price
                    ),
                )
            )

        historical_drop = (
            historical_drop
            or 0
        )

        peer_drop = (
            peer_drop
            or 0
        )

        if (
            historical_drop >= 45
            or peer_drop >= 45
        ):
            return (
                "possivel_erro_preco",
                "muito alta",
            )

        if historical_drop >= 25:
            return (
                "queda_historica",
                "alta",
            )

        if (
            peer_drop >= 15
            or historical_drop >= 10
            or score >= 70
        ):
            return (
                "promocao",
                "media",
            )

        return (
            "normal",
            "baixa",
        )

    # ==========================================================
    # CÁLCULOS
    # ==========================================================

    @staticmethod
    def _calculate_drop_percentage(
        current_price: float | None,
        reference_price: float | None,
    ) -> float | None:
        if (
            current_price is None
            or reference_price is None
        ):
            return None

        if (
            current_price <= 0
            or reference_price <= 0
        ):
            return None

        if (
            current_price
            >= reference_price
        ):
            return 0.0

        return round(
            (
                (
                    reference_price
                    - current_price
                )
                / reference_price
            )
            * 100,
            2,
        )

    @staticmethod
    def _calculate_discount_percentage(
        *,
        discount: float,
        reference_price: float,
    ) -> float:
        if (
            discount <= 0
            or reference_price <= 0
        ):
            return 0.0

        return round(
            (
                discount
                / reference_price
            )
            * 100,
            2,
        )