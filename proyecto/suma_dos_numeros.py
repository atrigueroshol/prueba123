from typing import Union


def read_number(prompt: str) -> Union[int, float]:
    """
    Lee un número desde consola.
    Acepta enteros y decimales (también con coma, p.ej. "1,5").
    """
    while True:
        raw = input(prompt).strip().replace(",", ".")
        try:
            return int(raw)
        except ValueError:
            try:
                return float(raw)
            except ValueError:
                print("Entrada no válida. Introduce un número (ej: 3 o 1,5).")


def main() -> None:
    a = read_number("Introduce el primer número: ")
    b = read_number("Introduce el segundo número: ")
    total = a + b

    # Formato limpio: si ambos son enteros, mostramos entero; si no, mostramos decimal.
    if isinstance(a, int) and isinstance(b, int):
        print(f"La suma es: {total}")
    else:
        if isinstance(total, float) and total.is_integer():
            print(f"La suma es: {int(total)}")
        else:
            print(f"La suma es: {total}")


if __name__ == "__main__":
    main()

