#def increment(ls:list[int], at:int, max_vales:list[int|None]) -> None:
#    ls[at] += 1
#    if ls[at] == max_vales[at]:
#        ls[at] = 0; increment(ls, at+1, max_vales)


def grab_values(from_:list[list[str]], indexes:list[int]) -> list[str]:
    *indexes, last = indexes
    out:list[str] = []
    for ls, index in zip(from_, indexes):
        out.append(ls[index])
    if not last: out.append('')
    else: out.append(str(last))

    return out



def to_number_system(n:int, to:list[int|None]) -> list[int]:
    out:list[int] = []
    for digit in to:
        if not digit: break
        out.append(n % digit)
        n //= digit
    out.append(n)
    return out



def main() -> None:
    lists:list[list[str]] = [
        ['a', 'b'],
        ['c', 'd', 'e'],
        ['e', 'f']
    ]


    lists_lengths:list[int|None] = [len(ls) for ls in lists]

    total_variations_amount = 1
    for length in lists_lengths: total_variations_amount*=length  # type:ignore
    lists_lengths.append(None)

    current_indexes:list[int] = [0]*(len(lists) + 1)


    for n in range(total_variations_amount):
        #print(current_indexes)
        print('.'.join(grab_values(lists, current_indexes)))
        current_indexes = to_number_system(n+1, lists_lengths)
        #increment(current_indexes, 0, lists_lengths)

if __name__ == '__main__': main()