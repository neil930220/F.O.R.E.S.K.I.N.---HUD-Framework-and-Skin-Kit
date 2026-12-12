"""Skin widget blocks for the notifications (1.5.0), appended to the end of a skin.ini:
  python3 tools/notify/skin_blocks.py eft|vanilla  (prints the block; the EFT file uses CRLF line ends)"""
import sys
F27, F28 = '[Opt.FontText]', '[Opt.FontBold]'   # the EFT skin's font options (Bender 27 / 28, or a game font)
def eft():
    # (1.5.0) the concept look: lime icons on dark fading plates, one-line cards, a framed task list, the task banner
    o=[]
    def w(name, **kv):
        o.append('[%s]' % name)
        for k,v in kv.items():
            o.append('%s=%s' % (k, v))
        o.append('')
    o.append("; ---- (1.5.0) notifications: the game's corner messages as cards (bottom right, newest at the bottom), the task list")
    o.append("; (right, under the clock) and the task banner (top). FORESKIN draws the messages because HideStock has Messages;")
    o.append("; Config\\FORESKIN\\Notify.ini says when it takes them over (Smooth Notifications installed = it steps back unless")
    o.append("; Takeover=Force), which card a message becomes and its one-line text ([Prefix]), and the times. F7 = samples.")
    o.append('')
    for i in range(4):
        if i == 0:
            o.append('; card %d (slot 0 = the newest): Ntf%dLine is the whole text, Ntf%dGlyph picks the picture (notify\\glyph_#)' % (i,i,i))
        c = 'NtfCard%d' % i
        w(c, Widget='Rect', Anchor='TopLeft', Pivot='TopLeft', X='2020', Y=str([1386, 1327, 1268.5, 1210][i]), Depth='20', Size='540x50',
          Fill='0,0,0,0', ShowWhen='Ntf%dOn'%i, FadeIn='0.15', FadeOut='0.25', Enabled='1', Immersive='1')
        w('NtfPlate%d'%i, Widget='Icon', Parent=c, Anchor='TopLeft', Pivot='TopLeft', X='0', Y='0', Depth='20',
          Size='540x50', Texture='notify\\plate.dds', Color='8,10,10,215', Enabled='1', Immersive='0')
        w('NtfSep%d'%i, Widget='Rect', Parent=c, Anchor='BottomLeft', Pivot='BottomLeft', X='0', Y='0', Depth='21',
          Size='540x1', Fill='232,232,224,45', Enabled='1', Immersive='0')
        w('NtfGlyph%d'%i, Widget='Icon', Parent=c, Anchor='Left', Pivot='Left', X='16', Y='0', Depth='22', Size='28x28',
          Texture='notify\\glyph_#.dds', Frames='12', Frame='Ntf%dGlyph'%i, Color='@NtfLime > @NtfWarn > @NtfBad by (Ntf%dHue > 0.9) * 0.5 + (Ntf%dGlyph == 11) * 0.5'%(i,i),
          ShowWhen='!Ntf%dSpin & Ntf%dCat != 3'%(i,i), Enabled='1', Immersive='1')
        w('NtfItem%d'%i, Widget='Icon', Parent=c, Anchor='Left', Pivot='Left', X='12', Y='0', Depth='22', Size='36x36',
          Source='Ntf%dIcon'%i, Color='@NtfLime', ShowWhen='Ntf%dCat == 3'%i, Enabled='1', Immersive='1')
        w('NtfSpin%d'%i, Widget='Icon', Parent=c, Anchor='Left', Pivot='Left', X='16', Y='0', Depth='22', Size='28x28',
          Texture='lib:notify/spin_#.dds', Frames='12', Frame='NtfSpin', Color='@NtfLime', ShowWhen='Ntf%dSpin'%i,
          Enabled='1', Immersive='1')
        w('NtfLine%d'%i, Widget='Text', Parent=c, Anchor='TopLeft', X='60', Y='20', Depth='23', Text='{Ntf%dLine}'%i,
          Font=F27, Size='20', Align='Left', Color='@NtfWhite', Shadow='1', Enabled='1', Immersive='0')
    o.append('; the task list: the active quest, its open objectives, then the done ones (a cross and a line through; done')
    o.append('; just now = a lime check). QstShow: Notify.ini TrackerMode (Flash = a few seconds after a change and while J is held)')
    q = 'NtfQuest'
    w(q, Widget='Rect', Anchor='TopRight', Pivot='TopRight', X='-13', Y='238.75', Depth='20', Size='460x270',
      Fill='0,0,0,0', ShowWhen='QstShow & Opt.NtfTracker', FadeIn='0.3', FadeOut='0.8', Enabled='1', Immersive='1')
    w('NtfQHead', Widget='Icon', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='0', Y='0', Depth='20', Size='460x52',
      Texture='notify\\plate.dds', Color='8,10,10,200', Enabled='1', Immersive='0')
    for c, anc, y in (('TL','TopLeft','0'), ('TR','TopRight','0'), ('BL','TopLeft','74 + QstRows * 34'), ('BR','TopRight','74 + QstRows * 34')):
        w('NtfQCorner'+c, Widget='Icon', Parent=q, Anchor=anc, Pivot=anc, X='0', Y=y, Depth='24', Size='22x22',
          Texture='notify\\corner_%s.dds' % c.lower(), Color='208,214,220,210', Enabled='1', Immersive='0')
    w('NtfQBullet', Widget='Icon', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='16', Y='17', Depth='22', Size='48x18',
      Texture='notify\\bullet.dds', Color='@NtfGrey', Enabled='1', Immersive='0')
    w('NtfQTasks', Widget='Text', Parent=q, Anchor='TopRight', X='-24', Y='20', Depth='23', Text='{NtfLblTasks} [{QstCount}]',
      Font=F28, Size='24', Align='Right', Color='@NtfWhite', Shadow='1', Enabled='1', Immersive='0')
    w('NtfQBar', Widget='Rect', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='0', Y='52', Depth='21', Size='460x40',
      Fill='70,74,72,170', Enabled='1', Immersive='0')
    w('NtfQName', Widget='Text', Parent=q, Anchor='TopLeft', X='16', Y='66', Depth='23', Text='{QstNameUp}',
      Font=F27, Size='22', Align='Left', Color='@NtfWhite', Shadow='1', Enabled='1', Immersive='0')
    w('NtfQActive', Widget='Text', Parent=q, Anchor='TopRight', X='-16', Y='68.5', Depth='23', Text='{NtfLblActive}',
      Font=F27, Size='15', Align='Right', Color='@NtfGrey', Shadow='1', Enabled='1', Immersive='0')
    # text Y from the measured Bender look (1440p shot): the capitals' middle = Y + 0.3 * Size - 1
    for i in range(5):
        y = 92 + i*34
        w('NtfQRowBg%d'%i, Widget='Icon', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='0', Y=str(y), Depth='20',
          Size='460x34', Texture='notify\\plate.dds', Color='8,10,10,165', ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
        w('NtfQBox%d'%i, Widget='Icon', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='14', Y=str(y+6), Depth='22',
          Size='22x22', Texture='notify\\box_#.dds', Frames='3', Frame='Qst%dDone'%i,
          Color='@NtfWhite > @NtfGrey > @NtfLime by Qst%dDone * 0.5'%i, ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
        w('NtfQRow%d'%i, Widget='Text', Parent=q, Anchor='TopLeft', X='46', Y=str(y+12.5), Depth='23', Text='{Qst%dText}'%i,
          Font=F27, Size='18', Align='Left', Color='@NtfWhite > @NtfGrey > @NtfLimeDim by Qst%dDone * 0.5'%i, Shadow='1',
          ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
        w('NtfQStrike%d'%i, Widget='Bar', Parent=q, Anchor='TopLeft', Pivot='TopLeft', X='46', Y=str(y+17.5), Depth='24',
          Size='400x2', Value='Qst%dLen * 0.024'%i, Fill='@NtfGrey', EmptyColor='0,0,0,0',
          ShowWhen='Qst%dOn & Qst%dDone == 1'%(i,i), Enabled='1', Immersive='1')
    o.append('; the task banner: a quest completed (NtfBKind 1) or failed (2), Notify.ini Banner / BannerSeconds')
    b = 'NtfBanner'
    w(b, Widget='Rect', Anchor='Top', Pivot='Top', X='0', Y='160', Depth='24', Size='760x96',
      Fill='8,10,10,205', ShowWhen='NtfBOn & Opt.NtfBanner', FadeIn='0.25', FadeOut='0.7', Enabled='1', Immersive='1')
    w('NtfBTop', Widget='Rect', Parent=b, Anchor='TopLeft', Pivot='TopLeft', X='0', Y='0', Depth='25', Size='760x2',
      Fill='232,232,224,110', Enabled='1', Immersive='0')
    w('NtfBBottom', Widget='Rect', Parent=b, Anchor='BottomLeft', Pivot='BottomLeft', X='0', Y='0', Depth='25', Size='760x2',
      Fill='232,232,224,110', Enabled='1', Immersive='0')
    w('NtfBBox', Widget='Icon', Parent=b, Anchor='Left', Pivot='Left', X='14', Y='0', Depth='26', Size='72x72',
      Texture='notify\\bracket.dds', Color='@Danger if NtfBKind == 2 else @NtfLime', Enabled='1', Immersive='0')
    # (a Frame= formula cannot hold an if: two pictures, each with its own ShowWhen)
    w('NtfBMark', Widget='Icon', Parent=b, Anchor='Left', Pivot='Left', X='28', Y='0', Depth='26', Size='44x44',
      Texture='notify\\glyph_10.dds', Color='@NtfLime', ShowWhen='NtfBKind != 2', Enabled='1', Immersive='1')
    w('NtfBMarkFail', Widget='Icon', Parent=b, Anchor='Left', Pivot='Left', X='28', Y='0', Depth='26', Size='44x44',
      Texture='notify\\glyph_11.dds', Color='@Danger', ShowWhen='NtfBKind == 2', Enabled='1', Immersive='1')
    w('NtfBTitle', Widget='Text', Parent=b, Anchor='Top', X='24', Y='20.5', Depth='26', Text='{NtfBTitle}',
      Font=F28, Size='36', Align='Center', Color='@NtfWhite', Shadow='2', Enabled='1', Immersive='0')
    w('NtfBName', Widget='Text', Parent=b, Anchor='Top', X='24', Y='67.5', Depth='26', Text='{NtfBNameUp}',
      Font=F27, Size='20', Align='Center', Color='@NtfGrey', Shadow='1', Enabled='1', Immersive='0')
    w('NtfBOk', Widget='Text', Parent=b, Anchor='TopRight', X='-16', Y='10', Depth='26', Text='{NtfLblOk}',
      Font=F27, Size='14', Align='Right', Color='@NtfGrey', ShowWhen='NtfBKind != 2', Enabled='1', Immersive='1')
    w('NtfBFail', Widget='Text', Parent=b, Anchor='TopRight', X='-16', Y='10', Depth='26', Text='{NtfLblFail}',
      Font=F27, Size='14', Align='Right', Color='@Danger', ShowWhen='NtfBKind == 2', Enabled='1', Immersive='1')
    sys.stdout.write('\n'.join(o))
def vanilla():
    o=[]
    def w(name, **kv):
        o.append('[%s]' % name)
        for k,v in kv.items():
            o.append('%s=%s' % (k, v))
        o.append('')
    o.append('; ---- (1.5.0) notifications, in the game\'s colours. The cards show only when HideStock has Messages (then FORESKIN')
    o.append('; draws the game\'s corner messages - Config\\FORESKIN\\Notify.ini); the quest tracker and the task banner are')
    o.append('; options (Options page, off by default: the game shows its own quest messages).')
    o.append('')
    HUE="@Alt if Ntf%dHue > 0.9 else @Hud"
    for i in range(4):
        w('NtfCard%d'%i, Widget='Rect', Anchor='TopLeft', Pivot='TopLeft', X='28', Y=str(28+i*40), Depth='20',
          Size='350x35', Fill='0,0,0,150', ShowWhen='Ntf%dOn'%i, FadeIn='0.15', FadeOut='0.25', Enabled='1', Immersive='1')
        w('NtfStrip%d'%i, Widget='Rect', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='0', Y='0', Depth='21',
          Size='3x35', Fill=HUE%i, Enabled='1', Immersive='0')
        w('NtfIcon%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='10', Y='0', Depth='21',
          Size='24x24', Source='Ntf%dIcon'%i, Color='@Hud', ShowWhen='!Ntf%dSpin'%i, Enabled='1', Immersive='1')
        w('NtfSpin%d'%i, Widget='Icon', Parent='NtfCard%d'%i, Anchor='Left', Pivot='Left', X='10', Y='0', Depth='21',
          Size='24x24', Texture='lib:notify/spin_#.dds', Frames='12', Frame='NtfSpin', Color='@Hud', ShowWhen='Ntf%dSpin'%i,
          Enabled='1', Immersive='1')
        w('NtfTitle%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='42', Y='6 if Ntf%dHasSub else 12'%i,
          Depth='22', Text='{Ntf%dTitle}'%i, Font='7', Size='15', Align='Left', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
        w('NtfSub%d'%i, Widget='Text', Parent='NtfCard%d'%i, Anchor='TopLeft', X='42', Y='20', Depth='22',
          Text='{Ntf%dSub}'%i, Font='7', Size='12', Align='Left', Color='@Dim', Shadow='0', ShowWhen='Ntf%dHasSub'%i,
          Enabled='1', Immersive='1')
        w('NtfBar%d'%i, Widget='Bar', Parent='NtfCard%d'%i, Anchor='BottomLeft', Pivot='BottomLeft', X='3', Y='0', Depth='22',
          Size='347x2', Value='Ntf%dRatio'%i, Fill='@Hud', EmptyColor='0,0,0,0', Enabled='1', Immersive='0')
    w('NtfQuest', Widget='Rect', Anchor='TopRight', Pivot='TopRight', X='-32', Y='40', Depth='20', Size='310x140',
      Fill='0,0,0,0', ShowWhen='QstShow & Opt.NtfTracker', FadeIn='0.3', FadeOut='0.8', Enabled='1', Immersive='1')
    w('NtfQuestName', Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='0', Y='0', Depth='22', Text='{QstName}',
      Font='7', Size='15', Align='Right', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
    w('NtfQuestLine', Widget='Rect', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y='21', Depth='21',
      Size='310x1', Fill='@Hud', Enabled='1', Immersive='0')
    for i in range(5):
        y=28+i*20
        w('NtfQuestBox%d'%i, Widget='Icon', Parent='NtfQuest', Anchor='TopRight', Pivot='TopRight', X='0', Y=str(y), Depth='22',
          Size='12x12', Texture='lib:notify/box_#.dds', Frames='2', Frame='Qst%dDone'%i, Color='@Hud', ShowWhen='Qst%dOn'%i,
          Enabled='1', Immersive='1')
        w('NtfQuestRow%d'%i, Widget='Text', Parent='NtfQuest', Anchor='TopRight', X='-18', Y=str(y-2), Depth='22',
          Text='{Qst%dText}'%i, Font='7', Size='12', Align='Right', Color='@Dim if Qst%dDone else @Hud'%i, Shadow='0',
          ShowWhen='Qst%dOn'%i, Enabled='1', Immersive='1')
    w('NtfBanner', Widget='Rect', Anchor='Top', Pivot='Top', X='0', Y='110', Depth='24', Size='420x62',
      Fill='0,0,0,150', ShowWhen='NtfBOn & Opt.NtfBanner', FadeIn='0.25', FadeOut='0.7', Enabled='1', Immersive='1')
    w('NtfBannerTitle', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='8', Depth='26', Text='{NtfBTitle}',
      Font='7', Size='20', Align='Center', Color='@Alt if NtfBKind == 2 else @Hud', Shadow='0', Enabled='1', Immersive='0')
    w('NtfBannerName', Widget='Text', Parent='NtfBanner', Anchor='Top', X='0', Y='36', Depth='26', Text='{NtfBName}',
      Font='7', Size='13', Align='Center', Color='@Hud', Shadow='0', Enabled='1', Immersive='0')
    sys.stdout.write('\n'.join(o))
if __name__ == '__main__':
    (eft if sys.argv[1:] == ['eft'] else vanilla)()
