from qgis.core import QgsProcessingProvider
from qgis.PyQt.QtGui import QIcon

from .fix_layer_algorithm import FixTranscadLayerAlgorithm


class IsraelTranscadFixProvider(QgsProcessingProvider):
    def loadAlgorithms(self) -> None:
        self.addAlgorithm(FixTranscadLayerAlgorithm())

    def id(self) -> str:
        return "israel_trancsad_fix"

    def name(self) -> str:
        return "Israel Transcad Fix"

    def icon(self) -> QIcon:
        return QgsProcessingProvider.icon(self)
