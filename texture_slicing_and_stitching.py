from PIL import Image
from PIL.Image import Image as ImageType
from parse_config import Config, TileCoord, TileCoordRange, Region
from os.path import isfile
#from general_validation import validate_path

# extracted for now
ILLEGAL_PATH_CHARACTERS:str = ":|><\"*?"
def validate_path(path:str|None) -> bool:
    if path == None: return True  # just so it accepts unspecifed paths, otherwise it would be handled elsewhere if they have to be specifed
    if not path: return False
    if (len(path) >= 3) and (path[1:3] == ':/') and (path[0] in "ABCDEF"): path = path[3:]
    if path:
        last_char:str = path[-1]
        if last_char.isspace(): return False
        if last_char == '.': return False
    for char in path:
        if char in ILLEGAL_PATH_CHARACTERS: return False
        if ord(char) < 32: return False
    return True


def get_offsets_from_size(x:int, y:int, tile_size_x:int, tile_size_y:int) -> tuple[int, int]:
    return x - tile_size_x, y - tile_size_y



def variate(base:str, n:int, region:Region, config:Config) -> str:
    variation:list[str]
    if not (region.use_names_list or region.flag_no_numbers): variation = [str(n)]
    elif region.use_names_list: variation = config.get_names_list_value(region.names_list_names, n)
    else: variation = []
    if region.fancy_variation_insert:
        if not region.even_fancier_variation_insert: return base.replace('%', ''.join(variation))
        for i, v in enumerate(variation):
            base = base.replace(f'<%{i}>', v)
        return base
    else: return f'{base}{''.join(variation)}'

def slice_image(config:Config) -> int:
    if config.type_ != Config.CUT: print('<!> Something went very very wrong and this is not the slice config help'); return -1
    image:ImageType = Image.open(config.texture_path)

    def crop_and_save_tile(
            x:int, y:int, 
            x_offset:int, y_offset:int,
            n:int,
            region:Region
        ) -> None:
        nonlocal config
        name:str = variate(region.tile_name, n, region, config)
        save_path:str = f'{config.export_path}{name}.png'
        if not validate_path(save_path): raise Exception(f'Invalid save path "{save_path}".')
        if region.save_mode == 1 and isfile(save_path): return

        nonlocal image
        cropped = image.crop((
            (x)*config.tile_size.x, (y)*config.tile_size.y, (x+1)*config.tile_size.x+x_offset, (y+1)*config.tile_size.y+y_offset
        ))
        cropped.save(save_path)

    for region in config.regions:
        n:int = region.start_index
        x_offset, y_offset = get_offsets_from_size(region.tile_size.x, region.tile_size.y, config.tile_size.x, config.tile_size.y)
        for coord in region.tile_coords:
            if type(coord) == TileCoord:
                crop_and_save_tile(coord.x, coord.y, x_offset, y_offset, n, region)
                n+=1
                continue

            if type(coord) == TileCoordRange:
                for coord_ in coord:
                    crop_and_save_tile(coord_[0], coord_[1], x_offset, y_offset, n, region)
                    n+=1
    return 0



def stitch_images(config:Config) -> int:
    if config.type_ != Config.SEW: print('<!> Something went very very wrong and this is not the stitch config help'); return -1

    #if isfile(config.export_path): print('[!] File already exists; not letting override as a safety measurement')

    width:int  = config.tile_size.x * config.grid_dimensions.x
    height:int = config.tile_size.y * config.grid_dimensions.y

    image:ImageType = Image.new(mode = "RGBA", size = (width, height))


    def load_and_place_tile(
            x:int, y:int,
            n:int,
            region:Region
        ) -> None:
        nonlocal config
        name:str = variate(region.tile_name, n, region, config)
        load_path:str = f'{config.base_dir_path}{name}.png'
        if not validate_path(load_path): raise Exception(f'Invalid load path "{load_path}".')

        #if not isfile(load_path): print(f'[!] Unknown file: {load_path}; ignoring'); return
        if not isfile(load_path): return

        nonlocal image
        tile:ImageType = Image.open(load_path)
        transformed:ImageType = tile.convert(mode='RGBA').transform(
            size=(width, height),
            method=Image.Transform.EXTENT,
            data = (
                (-x)*config.tile_size.x, (-y)*config.tile_size.y,
                ((config.grid_dimensions.x-x-1)*config.tile_size.x + region.tile_size.x), ((config.grid_dimensions.y-y-1)*config.tile_size.y+region.tile_size.y)),
            fill = 0, fillcolor = None
        )
        #print('SIZES: ', image.size, tile.size, transformed.size)
        #print('MODES: ', image.mode, tile.mode, transformed.mode)
        image.alpha_composite(transformed)

    for region in config.regions:
        n:int = region.start_index
        #x_offset, y_offset = get_offsets_from_size(region.tile_size.x, region.tile_size.y, config.tile_size.x, config.tile_size.y)
        for coord in region.tile_coords:
            if type(coord) == TileCoord:
                #load_and_place_tile(coord.x, coord.y, region.tile_size.x, region.tile_size.y, region.tile_name, n, region.flag_no_numbers, region.use_names_list, region.names_list_names, region.fancy_variation_insert)
                load_and_place_tile(coord.x, coord.y, n, region)
                continue

            if type(coord) == TileCoordRange:
                for coord_ in coord:
                    #x, y = convert_index_to_coordinate(index_, config.grid_dimensions.x)
                    load_and_place_tile(coord_[0], coord_[1], n, region)
                    n+=1

    image.save(config.export_path, format='png')
    return 0



def main() -> None:
    test = Image.open('src/grass/base.png')
    for x in range(4):
        for y in range(8):
            cropped = test.crop((
                (x)*16, (y)*16, (x+1)*16, (y+1)*16
            ))
            cropped.save(f'src/test_slice/{x}-{y}.png')

if __name__ == '__main__':
    main()