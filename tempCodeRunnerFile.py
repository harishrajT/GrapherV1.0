    def draw_point(self, x, y, g):
        px = self.zero_x + x * SMALL_BOX_PX * BIG_BOX_COUNT / UNIT_PER_CM
        py = self.zero_y - y * SMALL_BOX_PX * BIG_BOX_COUNT / UNIT_PER_CM
        s = g.point_size
        brush = QBrush(g.point_color)
        pen = QPen(g.point_color)
        pen.setWidth(2)
        shape = g.point_shape
        
        from PyQt5.QtGui import QPolygonF
        from PyQt5.QtCore import QPointF
        import math
        
        if shape == "Circle": 
            self.scene.addEllipse(px-s/2, py-s/2, s, s, pen, brush)
            
        elif shape == "Square": 
            self.scene.addRect(px-s/2, py-s/2, s, s, pen, brush)
            
        elif shape == "Triangle":
            triangle = QPolygonF([
                QPointF(px, py-s/2),
                QPointF(px-s/2, py+s/2),
                QPointF(px+s/2, py+s/2)
            ])
            self.scene.addPolygon(triangle, pen, brush)
            
        elif shape == "Star":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
            self.scene.addLine(px, py-s/2, px, py+s/2, pen)
            self.scene.addLine(px-s/2, py, px+s/2, py, pen)
            
        elif shape == "X":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
        
        elif shape == "Diamond":
            diamond = QPolygonF([
                QPointF(px, py-s/2),
                QPointF(px+s/2, py),
                QPointF(px, py+s/2),
                QPointF(px-s/2, py)
            ])
            self.scene.addPolygon(diamond, pen, brush)
            
        elif shape == "Plus":
            pen.setWidth(2)
            self.scene.addLine(px, py-s/2, px, py+s/2, pen)
            self.scene.addLine(px-s/2, py, px+s/2, py, pen)
            
        elif shape == "Cross":
            pen.setWidth(2)
            self.scene.addLine(px-s/2, py-s/2, px+s/2, py+s/2, pen)
            self.scene.addLine(px+s/2, py-s/2, px-s/2, py+s/2, pen)
            
        elif shape == "Pentagon":
            pentagon = QPolygonF()
            for i in range(5):
                angle = math.radians(90 - i * 72)
                pentagon.append(QPointF(px + s/2 * math.cos(angle), 
                                    py - s/2 * math.sin(angle)))
            self.scene.addPolygon(pentagon, pen, brush)
            
        elif shape == "Hexagon":
            hexagon = QPolygonF()
            for i in range(6):
                angle = math.radians(60 * i)
                hexagon.append(QPointF(px + s/2 * math.cos(angle), 
                                    py - s/2 * math.sin(angle)))
            self.scene.addPolygon(hexagon, pen, brush)
