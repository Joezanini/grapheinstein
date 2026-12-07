class Plain(name: String) extends Widget {
  def greet(msg: String): String = msg
  def this(n: Int) = this(n.toString)
  val keptValue = 1
  var keptVar = 2
  type Alias = String
}

object Plain {
  def helper(): Int = 1
}

case class Box(item: String)

trait Widget

object App {
  def hello(): Int = 1
}

enum Color {
  case Red
  case Green(code: Int)
}

def topLevel(x: Int): Int = x

extension (s: String)
  def shout(n: Int): String = s

given ord: Ord[Int] = null

given cmp(a: Int, b: Int): Int = a - b
