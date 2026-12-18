/*
  This Source Code Form is subject to the terms of the Mozilla Public
  License, v. 2.0. If a copy of the MPL was not distributed with this
  file, You can obtain one at http://mozilla.org/MPL/2.0/.
*/

#include "cr7.h"

#include "psx/archive.h"
#include "psx/mem.h"

#ifndef COUNT_OF
#define COUNT_OF(x) (sizeof(x) / sizeof(0[x]))
#endif

//Timeline in chart steps (200 BPM => 1 step = 75 ms, same moments as the original Psych events)
#define CR7_LYRICS_START 513 //Cristiano leaves while the lyrics play
#define CR7_LYRICS_END   635 //...and comes back

#define CR7_FLASH_STEPS   13 //Steps a white flash takes to fade out (~1 s)
#define CR7_FLASH_MAX    255 //Peak flash brightness (0-255)

#define CR7_OPP_OFFSET FIXED_DEC(1200,1) //Cristiano is moved this far off screen while hidden

//White flashes (Flash Camera events)
static const s32 cr7_flash_steps[] = {127, 255, 383, 416, 512, 636, 769, 895, 928, 1152};

//Lyrics (Text events)
static const struct
{
	s32 step;
	const char *text;
} cr7_lyrics[] = {
	{525, "ESTE"},
	{529, "PARTIDO"},
	{534, "VOY"},
	{537, "A GANAR"},
	{550, "NINO"},
	{558, "NO ME"},
	{561, "PODRAS"},
	{566, "DERROTAR"},
	{585, "JUNTO A MI AFICION"},
	{604, "GRITAREMOS"},
	{620, "SIUUUUUUUUUU"},
	{632, ""},
};

//Stage background structure
typedef struct
{
	//Stage background base structure
	StageBack back;
	
	//Textures
	IO_Data arc_back;
	Gfx_Tex tex_back0;
	
	//State
	u8 opp_hidden;
} Back_Cr7;

//Stage functions
void Back_Cr7_Tick(StageBack *back)
{
	Back_Cr7 *this = (Back_Cr7*)back;
	s32 step = stage.song_step;
	
	//Cristiano is replaced by the lyrics: slide him off screen and cancel it out of the camera focus
	if (stage.opponent != NULL)
	{
		u8 hide = (step >= CR7_LYRICS_START && step < CR7_LYRICS_END) ? 1 : 0;
		if (hide && !this->opp_hidden)
		{
			stage.opponent->x += CR7_OPP_OFFSET;
			stage.opponent->focus_x -= CR7_OPP_OFFSET;
			this->opp_hidden = 1;
		}
		else if (!hide && this->opp_hidden)
		{
			stage.opponent->x -= CR7_OPP_OFFSET;
			stage.opponent->focus_x += CR7_OPP_OFFSET;
			this->opp_hidden = 0;
		}
	}
}

void Back_Cr7_DrawFG(StageBack *back)
{
	(void)back;
	s32 step = stage.song_step;
	static const RECT screen = {0, 0, SCREEN_WIDTH, SCREEN_HEIGHT};
	
	//Lyrics: show the latest line that has already started
	const char *text = NULL;
	for (u8 i = 0; i < COUNT_OF(cr7_lyrics); i++)
	{
		if (step >= cr7_lyrics[i].step)
			text = cr7_lyrics[i].text;
		else
			break;
	}
	if (text != NULL && text[0] != '\0' && step < CR7_LYRICS_END)
		stage.font_bold.draw(&stage.font_bold, text, SCREEN_WIDTH2, 48, FontAlign_Center);
	
	//White flashes
	for (u8 i = 0; i < COUNT_OF(cr7_flash_steps); i++)
	{
		s32 d = step - cr7_flash_steps[i];
		if (d >= 0 && d < CR7_FLASH_STEPS)
		{
			u8 col = ((CR7_FLASH_STEPS - d) * CR7_FLASH_MAX) / CR7_FLASH_STEPS;
			Gfx_BlendRect(&screen, col, col, col, 1);
			break;
		}
	}
}

void Back_Cr7_DrawBG(StageBack *back)
{
	Back_Cr7 *this = (Back_Cr7*)back;
	
	//Slow parallax so the whole picture always covers the screen
	fixed_t fx = stage.camera.x / 2;
	fixed_t fy = stage.camera.y / 2;
	
	//Stadium: 256x256 texture stretched to 16:9
	RECT bg_src = {0, 0, 255, 255};
	RECT_FIXED bg_dst = {
		FIXED_DEC(-256,1) - fx,
		FIXED_DEC(-150,1) - fy,
		FIXED_DEC(512,1),
		FIXED_DEC(288,1)
	};
	
	Stage_DrawTex(&this->tex_back0, &bg_src, &bg_dst, stage.camera.bzoom);
}

void Back_Cr7_Free(StageBack *back)
{
	Back_Cr7 *this = (Back_Cr7*)back;
	
	//Free the archive
	Mem_Free(this->arc_back);
	
	//Free structure
	Mem_Free(this);
}

StageBack *Back_Cr7_New(void)
{
	//Allocate background structure
	Back_Cr7 *this = (Back_Cr7*)Mem_Alloc(sizeof(Back_Cr7));
	if (this == NULL)
		return NULL;
	
	//Set background functions
	this->back.tick = Back_Cr7_Tick;
	this->back.draw_fg = Back_Cr7_DrawFG;
	this->back.draw_md = NULL;
	this->back.draw_bg = Back_Cr7_DrawBG;
	this->back.free = Back_Cr7_Free;
	
	this->opp_hidden = 0;
	
	//Load background texture
	this->arc_back = IO_Read("\\WEEK5\\BACK.ARC;1");
	Gfx_LoadTex(&this->tex_back0, Archive_Find(this->arc_back, "back0.tim"), 0);
	
	return (StageBack*)this;
}
