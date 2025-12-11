from typing import Callable
import os
from parse_config import preprocessor, tokenize, parse, Config, Token
from texture_slicing_and_stitching import slice_image, stitch_images

from re import search as regex_search
#from re import match as regex_match


SCRIPT_VERSION:str = '2.2.1'
AVAILABLE_COMMANDS_MESSAGE:str = """\
exit -> terminates the execution
ls <optional --cut/--sew> <optional paths, the last bit after / is treated like a macro search filter> -> shows the list of avalible configs
cut <config name> -> uses that cut config to slice the specified texture by the defines regions, and saves them.
sew <config name> -> uses that sew config to stitch the specified textures in it by the defines regions, and saves it.

other:
define "<define name>" > <value> -> is a define promt, the assigned define will be passed into preprocessor
"""


STR_INVALID_COMMAND:str = '<!> Invalid command: '
STR_TOO_FEW_ARGUMENTS:str = 'Too few arguments provided.'
STR_TOO_MANY_ARGUMENTS:str = 'Too many arguments provided.'



CUT_CONFIGS_FOLDER = 'cut_configurations/'
SEW_CONFIGS_FOLDER = 'sew_configurations/'

def strip_until_a_slash(s:str) -> str:
    for i in range(len(s)-1, 0, -1):
        if s[i] in "\\/": return s[0:i]
    return ''
def split_at_last_slash(s:str) -> tuple[str,str]:
    for i in range(len(s)-1, 0, -1):
        if s[i] in "\\/": return s[0:i+1],s[i+1:]
    return '',s




def get_defines(file_path:str) -> list[str]:
    out:list[str] = []
    with open(file_path, 'r') as file:
        for line in file.readlines():
            if not line.isspace(): out.append(line.strip())
    return out



def get_avalible_configs(folder:str, file_extension:str, regex_filter:str|None, regex_check_function:Callable) -> tuple[list[tuple[str,int]], list[str], int]:
    configs_and_defines:list[str] = []
    if not os.path.isdir(folder): return [],[],-1
    configs_and_defines = os.listdir(folder)
    #print('folder and stuff', folder, configs_and_defines)
    if not configs_and_defines: return [],[],0
    configs:list[str] = []
    defines:list[tuple[str,int]] = []
    defines_names:list[str] = []
    folders:list[str] = []
    for config_or_define in configs_and_defines:
        if regex_filter and not regex_check_function(regex_filter, config_or_define[:-4]): continue
        if os.path.isdir(f'{folder}{config_or_define}'): folders.append(config_or_define); continue
        if config_or_define.endswith(file_extension):  configs.append (config_or_define[:-4]); continue
        if config_or_define.endswith('.defines'): 
            defines_names.append(config_or_define[:-8])
            defines.append((config_or_define[:-8], len(get_defines(f'{folder}/{config_or_define}'))))
            continue
    
    #print(f'{defines_names=};{configs=}')
    for config in configs:
        if config in defines_names: continue
        defines.append((config, 0))

    return defines, folders, 1



CUT_SELECTOR_FLAGS = ['--cut', '-c']
SEW_SELECTOR_FLAGS = ['--sew', '-s']
def execute_ls_command(ls_command:list[str]) -> None:
    regex_filter:str|None = None
    subfolder:str = ''
    do_display_cut_configs:bool  = True
    do_display_sew_configs:bool = True
    if ls_command:
        if ls_command[0] in CUT_SELECTOR_FLAGS:
            do_display_sew_configs = False
            ls_command.pop(0)
        elif ls_command[0] in SEW_SELECTOR_FLAGS:
            do_display_cut_configs = False
            ls_command.pop(0)
    if ls_command:
        regex_filter = ' '.join(ls_command)
        
    if regex_filter and '/' in regex_filter:
        subfolder, regex_filter = split_at_last_slash(regex_filter)
    #print(subfolder, regex_filter)
    #return

    cut_config_names:list[tuple[str,int]] = []
    sew_config_names:list[tuple[str,int]] = []
    cut_config_folders:list[str] = []
    sew_config_folders:list[str] = []
    #cut_search_return_code:int
    #sew_search_return_code:int

    if do_display_cut_configs:
        cut_config_names, cut_config_folders, return_code = get_avalible_configs(f'{CUT_CONFIGS_FOLDER}{subfolder}', '.cut', regex_filter, regex_search)
        if return_code == -1: print(f'[!] Unknown folder "{CUT_CONFIGS_FOLDER}{subfolder}".')
        if return_code == 0:  print(f'The folder "{CUT_CONFIGS_FOLDER}{subfolder}" is empty.')
        if return_code == 1\
        and not cut_config_names+cut_config_folders:
            print(f'No cut configs were found in folder "{CUT_CONFIGS_FOLDER}{subfolder}", while being filtered by "{regex_filter}" regex.')
    
    if do_display_sew_configs:
        sew_config_names, sew_config_folders, return_code = get_avalible_configs(f'{SEW_CONFIGS_FOLDER}{subfolder}', '.sew', regex_filter, regex_search)
        if return_code == -1: print(f'[!] Unknown folder "{SEW_CONFIGS_FOLDER}{subfolder}", ignoring.')
        if return_code == 0:  print(f'The folder "{SEW_CONFIGS_FOLDER}{subfolder}" is empty.')
        if return_code == 1\
        and not sew_config_names+sew_config_folders:
            print(f'No sew configs were found in folder "{SEW_CONFIGS_FOLDER}{subfolder}", while being filtered by "{regex_filter}" regex.')
    


    do_display_both:bool = do_display_cut_configs and do_display_sew_configs

    if cut_config_names+cut_config_folders:
        if do_display_both: print(' == Cut configurations ==')
        for folder_name in cut_config_folders: print(f'== {folder_name}')
        for config_name, defines_amount in cut_config_names:
            if defines_amount == 0: print(f'-- {config_name}'); continue
            print(f'-- {config_name} (expects {defines_amount} defines)')
    
    if sew_config_names+sew_config_folders:
        if do_display_both: print(' == Sew configurations ==')
        for folder_name in sew_config_folders: print(f'== {folder_name}')
        for config_name, defines_amount in sew_config_names:
            if defines_amount == 0: print(f'-- {config_name}'); continue
            print(f'-- {config_name} (expects {defines_amount} defines)')




def execute_cut_or_sew_command(cut_or_sew_command:list[str], type_:int, catch_errors:bool = True) -> None:
    config_file_name:str = ' '.join(cut_or_sew_command)
    config_file_path:str = f'{[CUT_CONFIGS_FOLDER,SEW_CONFIGS_FOLDER][type_]}{config_file_name}.{['cut','sew'][type_]}'
    if not os.path.isfile(config_file_path):
        print(f'[!] Unknown {['cut','sew'][type_]} configuration: "{config_file_path}"; file not found')
        return
    possible_defines_path:str = f'{config_file_path}.defines'
    defines:list[tuple[str, str]] = []
    defines_names:list[str]
    if os.path.isfile(possible_defines_path):
        with open(possible_defines_path, 'r') as f: defines_names = f.readlines()
        if '\n' in defines_names: defines_names.remove('\n')

        for define_name in defines_names:
            got:str = input(f'define "{define_name}" > ')
            if got == 'exit': exit()
            defines.append((define_name, got))
    
    with open(config_file_path, 'r') as config_file:
        preprocessed:str = preprocessor(config_file, defines)
        try:
            tokens:list[Token] = tokenize(preprocessed)
        except ValueError as e:
            print(f'[!] Error encountered while tokenizing config: {e}')
            return
        
        try:
            config:Config = parse(tokens, type_)
        except ValueError as e:
            print(f'[!] Error encountered while parsing config: {e}')
            return

        #print(config.export_path); return

        export_dir:str
        file_name:str = ''

        if config.export_path.endswith(('\\', '/')): export_dir = config.export_path
        else: export_dir, file_name = split_at_last_slash(config.export_path)
        if not os.path.isdir(export_dir): os.makedirs(export_dir)
        #stitch_images(config)
        if not catch_errors:
            match type_:
                case Config.CUT: slice_image(config)
                case Config.SEW: stitch_images(config)
            return
        try:
            match type_:
                case Config.CUT: slice_image(config)
                case Config.SEW: stitch_images(config)
        except Exception as e:
            print(f'[!] Error encountered while {['slicing','stitching'][type_]} the image: {e}')
            return
        
        if type_ == Config.CUT: print(f'Texture Config "{config_file_name}" was sucessfully used to slice texture {config.texture_path}; exported to: {config.export_path}')
        if type_ == Config.SEW: print(f'Texture Config "{config_file_name}" was sucessfully used to stitch atlas {file_name}; saved as: {config.export_path}')
        #print(f'Texture Config "{config_file_name}" was sucessfully used to {['slice','stitch'][type_]} texture {config.texture_path}; {['exported to','saved as'][type_]}: {config.export_path}')





def execute_command(command:list[str]) -> None:

    rest:list[str] = command[1:]
    match command[0]:
        case 'cut': execute_cut_or_sew_command(rest, Config.CUT)
        case 'sew': execute_cut_or_sew_command(rest, Config.SEW)
        case 'cut__': execute_cut_or_sew_command(rest, Config.CUT, catch_errors=False)
        case 'sew__': execute_cut_or_sew_command(rest, Config.SEW, catch_errors=False)
        case 'ls': execute_ls_command(rest)
        case 'view': ...
        case _:
            print(f'<!> Unknown command: {command[0]}')





# TODO: make support for wrapping sh*t in ""
def tokenise_command(raw_str:str) -> list[str]:
    raw_ls:list[str] = raw_str.strip().split()
    out:list[str] = []
    for el in raw_ls:
        if el: out.append(el)
    return out

def main() -> None:
    print(f'Axallia\'s Texture Inquilt (v{SCRIPT_VERSION})\nType a command "commandslist" to see avalible commands.')
    while True:
        print('')
        str_command:str = input('> ').strip()
        if str_command == 'exit': exit()
        if str_command == 'commandslist':
            print(AVAILABLE_COMMANDS_MESSAGE); continue
        
        command:list[str] = tokenise_command(str_command)
        execute_command(command)
        
        

if __name__ == '__main__':
    main()