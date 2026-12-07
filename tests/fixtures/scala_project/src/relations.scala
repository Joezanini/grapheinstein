import demo.Widget
import demo._
import java.util.List

class Child extends Widget with Marker {
  def run(): String = {
    val child = new Child()
    child.greet("hi")
    List
  }
}

trait Marker
