def multi(a: Int, b: String = "x")(using ctx: Ord[Int])(items: String*): Boolean =
  true

def bare(n: Int) = n

def id[A](value: A): A = value

def byName(x: => Int): Int = x
