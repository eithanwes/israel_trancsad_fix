from collections.abc import Callable
from typing import Any, Optional

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsFeatureSink,
    QgsGeometry,
    QgsProcessingAlgorithm,
    QgsProcessingContext,
    QgsProcessingException,
    QgsProcessingFeedback,
    QgsProcessingParameterDefinition,
    QgsProcessingParameterEnum,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterFeatureSource,
)

from .transcad_crs import get_transcad_crs

ITM_AUTHID = "EPSG:2039"

AUTO, FORWARD, INVERSE = 0, 1, 2
DIRECTION_OPTIONS = [
    "Auto (decide from the input layer's CRS)",
    "Forward: reproject to TransCAD TM, then label as EPSG:2039",
    "Inverse: reproject to EPSG:2039, label as TransCAD TM, reproject to EPSG:2039",
]
DIRECTION_NAMES = {FORWARD: "forward", INVERSE: "inverse"}

GeometryFn = Callable[[QgsGeometry], QgsGeometry]


def _advanced(
    param: QgsProcessingParameterDefinition,
) -> QgsProcessingParameterDefinition:
    """Mark a parameter as advanced, on both old and new QGIS APIs."""
    try:
        from qgis.core import Qgis

        flag = Qgis.ProcessingParameterFlag.Advanced
    except (ImportError, AttributeError):
        flag = QgsProcessingParameterDefinition.Flag.FlagAdvanced
    param.setFlags(param.flags() | flag)
    return param


class FixTranscadLayerAlgorithm(QgsProcessingAlgorithm):
    INPUT = "INPUT"
    DIRECTION = "DIRECTION"
    OUTPUT = "OUTPUT"

    def initAlgorithm(self, config: Optional[dict[str, Any]] = None) -> None:
        self.addParameter(
            QgsProcessingParameterFeatureSource(self.INPUT, "Input layer")
        )
        self.addParameter(
            _advanced(
                QgsProcessingParameterEnum(
                    self.DIRECTION,
                    "Shift direction",
                    options=DIRECTION_OPTIONS,
                    defaultValue=AUTO,
                )
            )
        )
        self.addParameter(QgsProcessingParameterFeatureSink(self.OUTPUT, "Fixed layer"))

    def _build_transforms(
        self, src_crs: QgsCoordinateReferenceSystem, context: QgsProcessingContext
    ) -> dict[int, GeometryFn]:
        # The TransCAD CRS uses the ITM projection on an unknown GRS80 datum, so
        # the shift *is* the Israel 1993 datum shift. A direct EPSG:2039 <->
        # TransCAD transform is a ballpark no-op; every step must go through
        # EPSG:4326 so the datum shift is applied exactly once.
        tc_crs = get_transcad_crs()
        itm = QgsCoordinateReferenceSystem(ITM_AUTHID)
        wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        ctx = context.transformContext()
        src_to_wgs84 = QgsCoordinateTransform(src_crs, wgs84, ctx)
        wgs84_to_tc = QgsCoordinateTransform(wgs84, tc_crs, ctx)
        wgs84_to_itm = QgsCoordinateTransform(wgs84, itm, ctx)
        tc_to_wgs84 = QgsCoordinateTransform(tc_crs, wgs84, ctx)
        src_to_itm = QgsCoordinateTransform(src_crs, itm, ctx)

        def forward(geom: QgsGeometry) -> QgsGeometry:
            # coordinates come out in TransCAD TM, and are then read as EPSG:2039
            g = QgsGeometry(geom)
            g.transform(src_to_wgs84)
            g.transform(wgs84_to_tc)
            return g

        def inverse(geom: QgsGeometry) -> QgsGeometry:
            # EPSG:2039 coordinates are read as TransCAD TM, then reprojected
            g = QgsGeometry(geom)
            g.transform(src_to_itm)
            g.transform(tc_to_wgs84)
            g.transform(wgs84_to_itm)
            return g

        def unchanged(geom: QgsGeometry) -> QgsGeometry:
            g = QgsGeometry(geom)
            g.transform(src_to_itm)
            return g

        return {FORWARD: forward, INVERSE: inverse, AUTO: unchanged}

    def _direction_from_crs(
        self, src_crs: QgsCoordinateReferenceSystem, feedback: QgsProcessingFeedback
    ) -> int:
        if src_crs.isGeographic():
            feedback.pushInfo(
                "Input is in geographic coordinates (lat/lon), as TransCAD exports "
                "WGS 84 layers: using forward."
            )
            return FORWARD
        feedback.pushInfo(
            f"Input is projected ({src_crs.authid() or src_crs.description()}): "
            "using inverse."
        )
        if src_crs.authid() != ITM_AUTHID:
            feedback.pushWarning(
                "The input is neither lat/lon nor EPSG:2039, so this may not be a "
                "TransCAD export. Check the result."
            )
        feedback.pushInfo(
            "If the result is still shifted (about 78 m), rerun with Shift "
            "direction set to Forward under Advanced parameters."
        )
        return INVERSE

    def processAlgorithm(
        self,
        parameters: dict[str, Any],
        context: QgsProcessingContext,
        feedback: QgsProcessingFeedback,
    ) -> dict[str, Any]:
        source = self.parameterAsSource(parameters, self.INPUT, context)
        if source is None:
            raise QgsProcessingException(
                self.invalidSourceError(parameters, self.INPUT)
            )
        src_crs = source.sourceCrs()
        if not src_crs.isValid():
            raise QgsProcessingException("The input layer has no CRS; set one first.")
        feedback.pushInfo(f"Input CRS: {src_crs.authid()} ({src_crs.description()})")

        direction = self.parameterAsEnum(parameters, self.DIRECTION, context)
        if direction == AUTO:
            direction = self._direction_from_crs(src_crs, feedback)
        else:
            feedback.pushInfo(f"Using {DIRECTION_NAMES[direction]} (set by the user).")

        transforms = self._build_transforms(src_crs, context)
        fix = transforms[direction]
        centre = QgsGeometry.fromPointXY(source.sourceExtent().center())
        before = transforms[AUTO](centre).asPoint()
        after = fix(centre).asPoint()
        dx, dy = after.x() - before.x(), after.y() - before.y()
        feedback.pushInfo(
            f"Shift at the layer centre: {dx:+.1f} m east, {dy:+.1f} m north "
            f"({(dx * dx + dy * dy) ** 0.5:.1f} m)."
        )

        sink, dest_id = self.parameterAsSink(
            parameters,
            self.OUTPUT,
            context,
            source.fields(),
            source.wkbType(),
            QgsCoordinateReferenceSystem(ITM_AUTHID),
        )
        if sink is None:
            raise QgsProcessingException(self.invalidSinkError(parameters, self.OUTPUT))

        total = source.featureCount() or 1
        for i, feature in enumerate(source.getFeatures()):
            if feedback.isCanceled():
                break
            if feature.hasGeometry():
                feature.setGeometry(fix(feature.geometry()))
            sink.addFeature(feature, QgsFeatureSink.Flag.FastInsert)
            feedback.setProgress(100 * i / total)

        feedback.pushInfo(f"Wrote {source.featureCount()} features in {ITM_AUTHID}.")
        return {self.OUTPUT: dest_id}

    def name(self) -> str:
        return "fix_transcad_layer"

    def displayName(self) -> str:
        return "Fix TransCAD Layer"

    def shortHelpString(self) -> str:
        return (
            "Corrects the coordinate shift (about 78 m) in a layer exported from "
            "TransCAD, and writes the result in Israel TM Grid (EPSG:2039).\n\n"
            "The direction of the shift depends on the CRS the layer was "
            "exported in, which Auto reads from the input layer:\n"
            "- lat/lon (e.g. EPSG:4326): forward. The coordinates are reprojected "
            "to the TransCAD Israel TM CRS and then labelled EPSG:2039.\n"
            "- projected (EPSG:2039): inverse. The coordinates are labelled as "
            "the TransCAD Israel TM CRS and reprojected to EPSG:2039.\n\n"
            "The log says which direction was used and how far the layer moved. "
            "To force a direction, set Shift direction under Advanced parameters."
        )

    def createInstance(self) -> "FixTranscadLayerAlgorithm":
        return FixTranscadLayerAlgorithm()
