from typing import TextIO, Self
from comment_stripping import strip_comments
import list_stacking
from re import search as regex_search

# so it doesn't go boom when I mess up in code
#MAX_ITER_CAP: int = 64
MAX_ITER_CAP: int = 512


def preprocessor(file:TextIO, defines:list[tuple[str, str]]) -> str:
    processed_lines:list[str] = []
    def is_define_line(line:str): return line.startswith('#define')
    def resolve_define_line(define_line:str) -> tuple[str, str]:
        from_buffer:list[str] = []
        from_:str = ''; to:str = ''
        for i, char in enumerate(define_line[8:]):
            if char.isspace():
                if not from_buffer: continue
                from_ = ''.join(from_buffer)
                to = define_line[8+i:].strip()
                break
            from_buffer.append(char)
        if not from_: raise ValueError(f'Invalid defenition line {define_line}; no information what map to what was provided')
        if not to:    raise ValueError(f'Invalid defenition line {define_line}; no information to what {from_} should be mapped to was provided')
        
        return from_, to
    
    def resolve_defines_in_a_line(line:str) -> str:
        nonlocal defines
        for define in defines:
            line = line.replace(f'{{{define[0]}}}', define[1])
        return line
    
    for line in file:
        if line.strip().startswith('//'): continue
        if is_define_line(line):
            defines.append(resolve_define_line(line))
            continue
        processed_lines.append(resolve_defines_in_a_line(line))

    return strip_comments(''.join(processed_lines))


class Token():
    def __init__(self) -> None:
        self.value = None
    token_type:str = 'Unknown'
    def __str__(self) -> str:
        return f'Token{self.token_type}<{self.value}>'



class TokenName(Token):
    def __init__(
        self,
        name:str
    ) -> None:
        self.name = name

        self.value = name
    token_type = 'Name'



class TokenPath(Token):
    def __init__(
        self,
        path:str
    ) -> None:
        self.path = path.replace('\\', '/')

        self.value = self.path
    token_type = 'Path'



class TokenColon(Token):
    def __init__(self) -> None:
        self.value = ':'
    token_type:str = 'Colon'

class TokenSemicolon(Token):
    def __init__(self) -> None:
        self.value = ';'
    token_type:str = 'Semicolon'



class TokenSize(Token):
    def __init__(
        self,
        x:int,
        y:int
    ) -> None:
        # not sure why I have these checks in here tho
        if (_type := type(x)) != int:
            raise ValueError(f'Failed size initialization, expected value of type int, but got "{x}" (type "{_type}") instead.')
        if (_type := type(y)) != int:
            raise ValueError(f'Failed size initialization, expected value of type int, but got "{y}" (type "{_type}") instead.')
        self.x = x
        self.y = y

        
        self.value = f'{x}x{y}'
    token_type = 'Size'

def parse_size(raw_size:str) -> TokenSize:
    tokens:list[str] = raw_size.split('x')
    if (token_len := len(tokens)) != 2:
        raise ValueError(f'Invalid size defenition "{raw_size}"; size should contain only 2 values, but got {token_len} instead.')
    
    if not tokens[0].isnumeric():
        raise ValueError(f'Invalid size defenition "{raw_size}"; size on X should be a valid unsigned integer')
    x:int = int(tokens[0])

    if not tokens[1].isnumeric():
        raise ValueError(f'Invalid size defenition "{raw_size}"; size on Y should be a valid unsigned integer')
    y:int = int(tokens[1])

    return TokenSize(x, y)



class TokenSwitch(Token):
    SAVE_MODE_OVERRIDE = 0x0
    SAVE_MODE_APPEND =   0x1

    FLAG_NO_NUMBERS = 0x8
    FLAG_USE_NAMES_LIST = 0x9
    FLAG_FANCY_VARIATION_INSERT = 0xA
    
    FLAG_IS_VERTICAL:int = 0x10
    FLAG_IS_RESTRICTED:int = 0x11

    remap:dict[str, int] = {
        'o': SAVE_MODE_OVERRIDE,
        'a': SAVE_MODE_APPEND,

        'nn': FLAG_NO_NUMBERS,
        'l': FLAG_USE_NAMES_LIST,
        'fi': FLAG_FANCY_VARIATION_INSERT,

        'v': FLAG_IS_VERTICAL,
        'r': FLAG_IS_RESTRICTED,

        '-override': SAVE_MODE_OVERRIDE,
        '-append': SAVE_MODE_APPEND,

        '-no_numbers': FLAG_NO_NUMBERS,
        '-list': FLAG_USE_NAMES_LIST,
        '-fancy_insert': FLAG_FANCY_VARIATION_INSERT,

        '-vertical': FLAG_IS_VERTICAL,
        '-restricted': FLAG_IS_RESTRICTED
    }

    def __init__(
        self,
        type_:str
    ) -> None:
        if not (type_ in TokenSwitch.remap):
            raise ValueError(f'Invalid switch -{type_}; Switch type is not recognized.')
        self.type = TokenSwitch.remap[type_]
    
        self.value = self.type
    token_type = 'Switch'



class TokenSquareParenOpen(Token):
    def __init__(self) -> None:
        self.value = '['
    token_type:str = 'SquareParenOpen'

class TokenSquareParenClose(Token):
    def __init__(self) -> None:
        self.value = ']'
    token_type:str = 'SquareParenClose'


class TokenSquiglyParenOpen(Token):
    def __init__(self) -> None:
        self.value = '{'
    token_type:str = 'SquiglyParenOpen'

class TokenSquiglyParenClose(Token):
    def __init__(self) -> None:
        self.value = '}'
    token_type:str = 'SquiglyParenClose'


class TokenRawIndeces(Token):
    def __init__(
        self,
        raw_indeces:str
    ) -> None:
        self.raw_indeces = raw_indeces

        self.value = raw_indeces
    token_type = 'RawIndeces'

class TokenIndex(Token):
    def __init__(
        self,
        index:int
    ) -> None:
        self.index = index
        
        self.value = index
    token_type = 'Index'

class TokenRange(Token):
    def __init__(
        self,
        index_start:int,
        index_end:int
    ) -> None:
        self.index_start = index_start
        self.index_end = index_end
        
        self.value = f'{index_start}-{index_end}'
    token_type = 'Range'

class TokenNumber(Token):
    def __init__(
        self,
        number:int
    ) -> None:
        self.number = number
        
        self.value = number
    token_type = 'Number'



class TileCoord():
    def __init__(self, x:int, y:int) -> None:
        self.x = x; self.y = y

class TileCoordRange():
    ITER_MODE_HORIZONTAL_UNRESTRICTED = 0b00
    ITER_MODE_VERTICAL_UNRESTRICTED   = 0b01
    ITER_MODE_HORIZONTAL_RESTRICTED   = 0b10
    ITER_MODE_VERTICAL_RESTRICTED     = 0b11

    ITER_MODE_FLAG_IS_VERTICAL = 0b01
    ITER_MODE_FLAG_IS_RESTRICTED = 0b10


    def __init__(
        self,
        x_start:int, y_start:int,
        x_end:int, y_end:int,
        wrap_x:int, wrap_y:int,
        mode:int
    ) -> None:
        self.x_start = x_start; self.y_start = y_start
        self.x_end = x_end; self.y_end = y_end
        self.mode = TileCoordRange.ITER_MODE_HORIZONTAL_UNRESTRICTED

        self.x_cur = self.x_start
        self.y_cur = self.y_start

        if self.x_end >= wrap_x: raise ValueError(f'End tile coord X ({self.x_end}) cannot be equal or bigger than grid dimensions on X ({wrap_x})')
        if self.y_end >= wrap_y: raise ValueError(f'End tile coord Y ({self.y_end}) cannot be equal or bigger than grid dimensions on Y ({wrap_y})')

        self.wrap_x = wrap_x; self.wrap_y = wrap_y

        self.mode = mode

        self.__i = 0
    
    @classmethod
    def from_tile_coords(cls, start:TileCoord, end:TileCoord, grid_dimensions:TokenSize, mode:int) -> Self:
        return cls(start.x, start.y, end.x, end.y, grid_dimensions.x, grid_dimensions.y, mode)
    
    def __iter__(self):
        
        match self.mode:
            case TileCoordRange.ITER_MODE_HORIZONTAL_UNRESTRICTED:
                while self.y_cur <= self.y_end:
                    while \
                    (
                        (self.x_cur <= self.x_end)
                    and (self.y_cur == self.y_end)
                    ) \
                    or (
                        (self.x_cur < self.wrap_x)
                    and (self.y_cur != self.y_end)
                    ):
                        yield self.x_cur, self.y_cur
                        self.x_cur += 1
                    while self.x_cur >= self.wrap_x:
                        self.x_cur -= self.wrap_x
                        self.y_cur += 1
                    if  (self.y_cur >= self.y_end) \
                    and (self.x_cur >= self.x_end): break
                    #print(self.x_cur, self.y_cur, self.__i, self.x_end, self.y_end)

                    self.__i+=1
                    if self.__i>MAX_ITER_CAP: raise ValueError('okay something went wrong tf (hu)')
            
            case TileCoordRange.ITER_MODE_VERTICAL_UNRESTRICTED:
                while self.x_cur <= self.x_end:
                    while \
                    (
                        (self.y_cur <= self.y_end)
                    and (self.x_cur == self.x_end)
                    ) \
                    or (
                        (self.y_cur < self.wrap_y)
                    and (self.x_cur != self.x_end)
                    ):
                        yield self.x_cur, self.y_cur
                        self.y_cur += 1
                        #print(self.x_cur, self.y_cur, end=' ; ')
                    while self.y_cur >= self.wrap_y:
                        self.y_cur -= self.wrap_y
                        self.x_cur += 1
                    if  (self.y_cur >= self.y_end) \
                    and (self.x_cur >= self.x_end): break
                    #print(self.x_cur)

                    self.__i+=1
                    if self.__i>MAX_ITER_CAP: raise ValueError('okay something went wrong tf (vu)')

            case TileCoordRange.ITER_MODE_HORIZONTAL_RESTRICTED:
                while (self.y_cur <= self.y_end):
                    while (self.x_cur <= self.x_end):
                        yield self.x_cur, self.y_cur
                        self.x_cur += 1
                    while self.x_cur >= self.x_end:
                        self.x_cur -= self.x_end + 1
                        self.x_cur += self.x_start
                        self.y_cur += 1

                    self.__i+=1
                    if self.__i>MAX_ITER_CAP: raise ValueError('okay something went wrong tf (hr)')
            
            case TileCoordRange.ITER_MODE_VERTICAL_RESTRICTED:
                while (self.x_cur <= self.x_end):
                    while (self.y_cur <= self.y_end):
                        yield self.x_cur, self.y_cur
                        self.y_cur += 1
                    while self.y_cur >= self.y_end:
                        self.y_cur -= self.y_end + 1
                        self.y_cur += self.y_start
                        self.x_cur += 1

                    self.__i+=1
                    if self.__i>MAX_ITER_CAP: raise ValueError('okay something went wrong tf (hr)')





def parse_tile_coords(raw_coords:str|None, grid_dimentions:TokenSize, range_mode:int) -> list[TileCoord|TileCoordRange]:
    #test_data:str = '0, 2, (0;4), (2; 4), 5-8, 0-(3;7), (3; 1)-9, (0; 1)-(1; 2)'

    #max_index:int = grid_dimentions.x * grid_dimentions.y - 1
    zero_coord:TileCoord = TileCoord(0,0)
    max_coord:TileCoord = TileCoord(grid_dimentions.x-1, grid_dimentions.y-1)

    if not raw_coords: return [TileCoordRange.from_tile_coords(zero_coord, max_coord, grid_dimentions, range_mode)]

    objects:list[str] = [s.strip().replace(' ','').replace('\n','').replace('\t','') for s in raw_coords.split(',')]
    tile_coords:list[TileCoord|TileCoordRange] = []
    #print(objects)

    def is_macro(s:str) -> bool: return s[0] == '(' and s[-1] == ')'
    def resolve_macro(macro:str) -> TileCoord:
        __semicolon_count:int = macro.count(';')
        if __semicolon_count == 0: raise ValueError(f'Invalid macro defenition: {macro}; no semicolons found.')
        if __semicolon_count > 1:  raise ValueError(f'Invalid macro defenition: {macro}; too many semicolons found.')

        vals:tuple[str, str] = tuple([s for s in macro[1:-1].split(';')])  # type:ignore
        if not vals[0].isnumeric(): raise ValueError(f'Invalid macro defenition: {macro}; first argument "{vals[0]}" is not a non-negative base 10 integer.')
        if not vals[1].isnumeric(): raise ValueError(f'Invalid macro defenition: {macro}; second argument "{vals[1]}" is not a non-negative base 10 integer.')
        
        nonlocal grid_dimentions
        #return int(vals[0]) + int(vals[1])*grid_dimentions.x
        return TileCoord( int(vals[0]),int(vals[1]) )
    def resolve_numeric(i:str) -> TileCoord:
        if not i.isnumeric(): ValueError(f'Invalid index: {i}; expected a positive int.')
        n:int = int(i)
        x:int = n % grid_dimentions.x
        y:int = n // grid_dimentions.x
        return TileCoord(x, y)
    
    def resolve_index(index:str) -> TileCoord:
        if index.isnumeric(): return resolve_numeric(index)
        if is_macro(index):   return resolve_macro(index)
        raise ValueError(f'Invalid index "{index}"; expected either a base 10 integer or a macro in format of "(<x>; <y>)"')

    def is_range(s:str) -> bool: return '-' in s
    def resolve_range(range_:str) -> TileCoordRange:
        __dash_count:int = range_.count('-')
        if __dash_count == 0: raise ValueError(f'Invalid range defenition: "{range_}"; no dashes found.')
        if __dash_count > 1:  raise ValueError(f'Invalid range defenition: "{range_}"; too many dashes found.')

        vals:tuple[str, str] = tuple([s for s in range_.split('-')])  # type:ignore
        nonlocal max_coord
        nonlocal zero_coord
        #print(max_index)
        match (
            ((vals[0] != '') << 1)
            + (vals[1] != '')
        ):
            case 0b11:
                return TileCoordRange.from_tile_coords(
                    resolve_index(vals[0]),
                    resolve_index(vals[1]),
                    grid_dimentions, range_mode
                )
            case 0b10:
                return TileCoordRange.from_tile_coords(
                    resolve_index(vals[0]),
                    max_coord,
                    grid_dimentions, range_mode
                )
            case 0b01:
                return TileCoordRange.from_tile_coords(
                    zero_coord,
                    resolve_index(vals[1]),
                    grid_dimentions, range_mode
                )
            case _:
                return TileCoordRange.from_tile_coords(
                    zero_coord,
                    max_coord,
                    grid_dimentions, range_mode
                )

    for obj in objects:
        if is_range(obj):
            tile_coords.append(resolve_range(obj))
            continue
        tile_coords.append(resolve_index(obj))

    return tile_coords



def is_valid_name(name:str) -> bool:
    for char in name:
        if not (char in 'abcdefghijklnmopqrstuvwxyz_-0123456789.%<>'):
            return False
    return True

def tokenize(file:str) -> list[Token]:
    buffer:list[str] = []
    tokens:list[Token] = []

    is_parsing_indeces:bool = False

    def save_token() -> None:
        nonlocal buffer
        sbuffer = ''.join(buffer).strip()
        buffer = []
        if len(sbuffer) == 0:
            return
        
        if is_parsing_indeces:
            tokens.append(
                TokenRawIndeces(sbuffer)
            ); return
        
        if '/' in sbuffer \
        or '\\'in sbuffer:
            tokens.append(
                TokenPath(sbuffer)
            ); return
        
        if 'x' in sbuffer \
        and sbuffer[0] .isnumeric() \
        and sbuffer[-1].isnumeric():
            tokens.append(
                parse_size(sbuffer)
            ); return
        
        #print(f'SBUFFER:"{sbuffer}"')
        if sbuffer[0] == '-':
            tokens.append(
                TokenSwitch(sbuffer[1:])
            ); return
        
        if sbuffer.isnumeric():
            tokens.append(
                TokenNumber(int(sbuffer))
            ); return
        
        if is_valid_name(sbuffer):
            tokens.append(
                TokenName(sbuffer)
            ); return
        

    prev_char:str = ''
    for char in file:
        if char.isspace():
            if len(buffer) == 0:
                continue
            if is_parsing_indeces:
                buffer.append(' ')
                continue
            save_token()
        
        match char:
            case ':':
                if prev_char in "ABCDEF": buffer.append(char); continue
                save_token()
                tokens.append(
                    TokenColon()
                )
            
            case '[':
                save_token()
                tokens.append(
                    TokenSquareParenOpen()
                )
                is_parsing_indeces = True
            case ']':
                save_token()
                tokens.append(
                    TokenSquareParenClose()
                )
                is_parsing_indeces = False
            case '{':
                save_token()
                tokens.append(
                    TokenSquiglyParenOpen()
                )
            case '}':
                save_token()
                tokens.append(
                    TokenSquiglyParenClose()
                )
            
            case _:
                buffer.append(char)
        prev_char = char
    save_token()

    return(tokens)




class Region():
    def __init__(
            self,
            tile_name:str,
            tile_size:TokenSize
        ) -> None:
        self.tile_name = tile_name
        self.tile_size = tile_size
        self.tile_coords:list[TileCoord|TileCoordRange] = []
        self.start_index:int = 0

        self.save_mode:int = 0
        self.flag_no_numbers:bool = False
        self.use_names_list:bool = False
        self.names_list_names:list[str] = []
        self.fancy_variation_insert:bool = False
        self.even_fancier_variation_insert = False

        self.range_mode = TileCoordRange.ITER_MODE_HORIZONTAL_UNRESTRICTED
    
    def apply_switch(
            self,
            switch:TokenSwitch
        ) -> None:
        
        match switch.value:
            case TokenSwitch.SAVE_MODE_OVERRIDE:
                self.save_mode = 0
            case TokenSwitch.SAVE_MODE_APPEND:
                self.save_mode = 1
            
            case TokenSwitch.FLAG_NO_NUMBERS:
                self.flag_no_numbers = True
            case TokenSwitch.FLAG_USE_NAMES_LIST:
                self.use_names_list = True

            case TokenSwitch.FLAG_FANCY_VARIATION_INSERT:
                self.fancy_variation_insert = True
                if regex_search('<%\\d+>', self.tile_name): self.even_fancier_variation_insert = True
            
            case TokenSwitch.FLAG_IS_VERTICAL:
                self.range_mode |= TileCoordRange.ITER_MODE_FLAG_IS_VERTICAL
            case TokenSwitch.FLAG_IS_RESTRICTED:
                self.range_mode |= TileCoordRange.ITER_MODE_FLAG_IS_RESTRICTED
    
    def add_names_list(self, list_name:str) -> None:
        self.use_names_list = True
        self.names_list_names.append(list_name)
    
    def set_indeces(
            self,
            tile_indeces:list[TileCoord|TileCoordRange]
        ) -> None:
        self.tile_coords = tile_indeces
    
    def set_start_index(
            self,
            start_index:int
        ) -> None:
        self.start_index = start_index
    
    def __repr__(self) -> str:
        return f'TextureRegion<{self.tile_name}; {self.tile_size}; {self.tile_coords}={self.start_index}>'

class Config():
    CUT = 0
    SEW = 1

    def __init__(
            self,
            type_:int
        ) -> None:
        self.regions:list[Region] = []
        self.names_lists:dict[str,tuple[list[str], int]] = {}

        self.tile_size:TokenSize = TokenSize(16, 16)
        self.grid_dimensions:TokenSize = TokenSize(4, 4)

        self.type_ = type_
    
    # this is unused but please do not delete it cus it will break
    def set_texture_path(
            self,
            texture_path:str
        ) -> None:
        self.texture_path = texture_path
    def set_base_dir_path(
            self,
            base_dir_path:str
        ) -> None:
        self.base_dir_path = base_dir_path
    
    def set_tile_size(
            self,
            tile_size:TokenSize
        ) -> None:
        self.tile_size = tile_size
    def set_grid_dimensions(
            self,
            grid_dimensions:TokenSize
        ) -> None:
        self.grid_dimensions = grid_dimensions
    def get_grid_dimensions(
            self
        ) -> TokenSize:
        if hasattr(self, 'grid_dimensions'): return self.grid_dimensions
        raise ValueError('Cannot parse region indeces without knowing grid dimentions; define it before the regions.')
    
    def get_tile_size(
            self
        ) -> TokenSize:
        if hasattr(self, 'tile_size'): return self.tile_size
        raise ValueError('Cannot parse region indeces without knowing tile size; define it before the regions.')
    
    def set_regions(
            self,
            regions:list[Region]
        ) -> None:
        self.regions = regions

    def add_region(
            self,
            region:Region
        ) -> None:
        self.regions.append(region)
    
    def set_export_path(
            self,
            export_path:str
        ) -> None:
        self.export_path = export_path

    def set_variable(
            self,
            variable:int
        ) -> None:
        self.variable = variable

    def add_names_list(
        self,
        list_name:str,
        names_list:list[str]
    ) -> None:
        self.names_lists[list_name] = names_list, len(names_list)
    
    def get_names_list_value(
        self,
        names_list_names:list[str],
        n:int
    ) -> list[str]:
        lists:list[list[str]] = []
        list_lengths:list[int|None] = []
        for list_name in names_list_names:
            if not list_name in self.names_lists: raise ValueError(f'Cannot get names list "{list_name}"; config of this name was never specified.')
            ls, length = self.names_lists[list_name]
            lists.append(ls)
            list_lengths.append(length)
        
        list_lengths.append(None)
        
        return list_stacking.grab_values(lists, list_stacking.to_number_system(n, list_lengths))


    def __repr__(self) -> str:
        return f'{['Cut','Sew'][self.type_]}Config<texture={self.texture_path};export={self.export_path};tile_size={self.tile_size};grid_dimensions={self.grid_dimensions};regions={self.regions};names_lists={self.names_lists}>'


def parse(tokens:list[Token], type_:int) -> Config:
    config:Config = Config(type_)

    tokens.reverse()  # popping data from the start is slow as it involves alot of data shifting, and reversing moves tokens from the start to the end, so there is no such problem

    def try_fetch_token(type_:type[Token], name_parsing:str, error_on_invalid_type:bool = True, error_on_missing:bool = True) -> Token:
        nonlocal tokens
        if error_on_missing and not tokens: raise ValueError(f'Invalid {name_parsing}; No token of type "{type_.token_type}" was found, reached end of file.')
        token:Token = tokens.pop(-1)
        if error_on_invalid_type and type(token) != type_: raise ValueError(f'Invalid {name_parsing}; No token of type "{type_.token_type}" was found, instead got "{token}"')
        return token
    def check_if_next_token_is(type_:type[Token], name_parsing:str, error_on_missing:bool = True):
        nonlocal tokens
        if error_on_missing and not tokens: raise ValueError(f'Invalid {name_parsing}; No token of type "{type_.token_type}" was found, reached end of file.')
        return type(tokens[-1]) == type_
    def try_parse_variable_assignment() -> None:
        name:str = try_fetch_token(TokenName, 'value assignment').value  # type:ignore
        
        if name == 'list':
            list_name:str = 'null'
            if check_if_next_token_is(TokenName, '', error_on_missing=False):
                list_name = try_fetch_token(TokenName, '').value  #type:ignore
            try_fetch_token(TokenColon, 'value assignment')  # type:ignore
            try_fetch_token(TokenSquareParenOpen, 'names_list')  # type:ignore
            raw_names_list:list[str] = try_fetch_token(TokenRawIndeces, 'names_list').value.split(',')  # type:ignore
            names_list:list[str] = [a.strip() for a in raw_names_list]
            names_list:list[str] = ['' if a=='_' else a for a in names_list]
            try_fetch_token(TokenSquareParenClose, 'names_list')  # type:ignore
            config.add_names_list(list_name, names_list)
            return
        try_fetch_token(TokenColon, 'value assignment')  # type:ignore

        if name == 'regions': try_parse_regions(); return
        if name in ['texture', 'export', 'base_directory']:
            path:str = try_fetch_token(TokenPath, f'{name} assignment').value  # type:ignore
            match name:
                case 'texture': config.texture_path = path
                case 'export':  config.export_path  = path
                case 'base_directory': config.base_dir_path = path
            return
        if name == 'tile_size':
            size:TokenSize = try_fetch_token(TokenSize, f'tile_size assignment')  # type:ignore
            config.tile_size = size
            return
        if name == 'grid_dimensions':
            size:TokenSize = try_fetch_token(TokenSize, f'grid_dimensions assignment')  # type:ignore
            config.grid_dimensions = size
            #print(size)
            return
        
        raise ValueError(f'Unknown property name "{name}"')
        
    def try_parse_regions() -> None:
        try_fetch_token(TokenSquiglyParenOpen, 'regions')  # type:ignore
        while try_parse_region(): pass
        try_fetch_token(TokenSquiglyParenClose, 'regions')  # type:ignore

    def try_parse_region() -> bool:
        if check_if_next_token_is(TokenPath, 'region name'): name:str = try_fetch_token(TokenPath, 'region name').value  # type:ignore
        else: name:str = try_fetch_token(TokenName, 'region name').value  # type:ignore
        

        if name == '_': name = ''
        if check_if_next_token_is(TokenSize, 'region individual texture size'):
            size:TokenSize = try_fetch_token(TokenSize, 'region individual texture size')  # type:ignore
        else: size = config.get_tile_size()
        region:Region = Region(name, size)
        while type(token := try_fetch_token(TokenSwitch, 'region flags', error_on_invalid_type=False)) == TokenSwitch:
            if token.type == TokenSwitch.FLAG_USE_NAMES_LIST:
                list_name:str
                if check_if_next_token_is(TokenName, '', error_on_missing=False): list_name = try_fetch_token(TokenName, '').value  #type:ignore
                else: list_name = 'null'
                region.add_names_list(list_name)
            region.apply_switch(token)
        if type(token) != TokenSquareParenOpen: raise ValueError(f'Invalid region; No indeces list was found, instead got token "{token}"')

        region.set_indeces(
            parse_tile_coords(try_fetch_token(TokenRawIndeces, 'region indeces').value, config.get_grid_dimensions(), region.range_mode)
        )
        try_fetch_token(TokenSquareParenClose, 'region indeces end')

        if check_if_next_token_is(TokenNumber, 'region start index'):
            token = tokens.pop(-1)
            region.set_start_index(token.value)  # type:ignore
        
        config.add_region(region)
        return not check_if_next_token_is(TokenSquiglyParenClose, 'regions')

    while tokens:
        try_parse_variable_assignment()
    
    if not hasattr(config, ['texture_path','base_dir_path'][type_]): raise ValueError(f'Invalid texture {["cutting","sewing"][type_]} config; Missing the {["texture","base_directory"][type_]} field.')
    if not hasattr(config, 'export_path'):  raise ValueError(f'Invalid texture {["cutting","sewing"][type_]} config; Missing the export field.')
    if not hasattr(config, 'regions'):      raise ValueError('Invalid texture {["cutting","sewing"][type_]} config; Missing the regions field.')

    if type_ == Config.SEW and config.export_path.endswith('/'): raise ValueError('Invalid texture sewing config; "export" field should be a file, not a folder.')

    return config

# just debug stuff
def main() -> None:
    #print(parse_indeces('', TokenSize(4, 4)))

    debug_tokens:list[Token] = [
        TokenName('texture'),
        TokenColon(),
        TokenPath('src/grass/base.png'),
    ]


    with open('src/slicer_configurations/frostbite.armor.layerN', 'r') as file:
        preprocessed:str = preprocessor(file, [])
        tokens = tokenize(preprocessed)
        config = parse(tokens, Config.CUT)
        

    print('- TOKENS -')
    for token in tokens:
        print(token, end=' ')
    print('\n- -')

    print(config)
    
if __name__ == '__main__':
    main()