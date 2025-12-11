from io import TextIOBase

def strip_comments(source:str|TextIOBase) -> str:
    if (isinstance(source, TextIOBase)): source = source.read()
    out:list[str] = []

    # -1 means reading text normally
    # 0 means a //|/* comment possibility
    # 1 means a // comment, and end stripping stuff out when hit a \n
    # 2 means a /* comment, and stop stripping stuff when confirmed a */ sequence
    # 3 means is ready to expect a / after the *, and get back to reading stuff normally
    comment:int = -1
    for char in source:
        if char == '/':
            if comment == 0:  comment = 1; continue
            if comment == -1: comment = 0; continue
            if comment == 3: comment = -1; continue
        if char == '*':
            if comment == 0: comment = 2; continue
            if comment == 2: comment = 3; continue
        if char == '\n':
            if comment == 1: comment = -1
        
        if comment == -1: out.append(char)
        if comment == 0: out.append('/'); out.append(char); comment = -1
        if comment == 3: comment = 2
    
    if comment == 0: out.append('/')

    return ''.join(out)



def main() -> None:
    test_data:str = """{
        "eugh": "bleugh",
        "say": "gex", //gay sex
        "this_is_sesbian":/*very important stuff*/ "lex/*not sex cus yes*/"
    }"""

    print(strip_comments(test_data))
if __name__ == '__main__': main()