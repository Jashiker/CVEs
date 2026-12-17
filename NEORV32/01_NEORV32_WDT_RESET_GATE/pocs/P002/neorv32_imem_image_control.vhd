library ieee;
use ieee.std_logic_1164.all;

package neorv32_imem_image is

type rom_t is array (0 to 255) of std_ulogic_vector(31 downto 0);
constant image_size_c : natural := 72;
constant image_data_c : rom_t := (
x"000002b7",
x"04428293",
x"30529073",
x"fffb02b7",
x"0002a403",
x"00245413",
x"00347713",
x"02041063",
x"00123337",
x"40330313",
x"0062a023",
x"0062a023",
x"0002a223",
x"12300493",
x"0000006f",
x"45600493",
x"0000006f",
x"0000006f",
others => (others => '-')
);

end package;
