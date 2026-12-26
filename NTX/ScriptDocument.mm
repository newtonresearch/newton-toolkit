/*
	File:		ScriptDocument.mm

	Abstract:	An NTXScriptDocument uses NSTextStorage for persistent text storage
					and displays itself in the main project window using an NTXEditorView:NSTextView
					controlled by an NTXScriptViewController.

	Written by:		Newton Research, 2014.
*/

#import "NTXDocument.h"
#import "NewtonKit.h"
#import "ScriptViewController.h"

extern Ref		ParseFile(const char * inFilename);
extern Ref		ParseFileOrThrow(const char * inFilename);


/* -----------------------------------------------------------------------------
	N T X S c r i p t D o c u m e n t
----------------------------------------------------------------------------- */
@interface NTXScriptDocument ()
{
	NSTextStorage * _textStorage;
}
@end


@implementation NTXScriptDocument


/* -----------------------------------------------------------------------------
	Initialize.
----------------------------------------------------------------------------- */

- (id)init
{
	if (self = [super init]) {
		_textStorage = nil;
	}
	return self;
}


- (NSString *)storyboardName
{ return @"Script"; }


/* -----------------------------------------------------------------------------
	Read NewtonScript text from disk.
	NSTextView * txView = viewController.targetView; -- how do we put textStorage into this?
----------------------------------------------------------------------------- */

- (BOOL)readFromURL:(NSURL *)url ofType:(NSString *)typeName error:(NSError * __autoreleasing *)outError
{
	[self.undoManager disableUndoRegistration];

	NSDictionary * docAttrs = nil;

	// set font
	NSFont * txFont = [NSFont fontWithName:@"Menlo" size:11.0];
	// calculate tab width
	NSFont * charWidthFont = [txFont screenFontWithRenderingMode:NSFontDefaultRenderingMode];
	NSInteger tabWidth = 3;	// [NSUserDefaults.standardUserDefaults integerForKey:@"TabWidth"];
	CGFloat charWidth = [@" " sizeWithAttributes:[NSDictionary dictionaryWithObject:charWidthFont forKey:NSFontAttributeName]].width;
	if (charWidth == 0)
		charWidth = [charWidthFont maximumAdvancement].width;
	// use a default paragraph style, but with the tab width adjusted
	NSMutableParagraphStyle * txStyle = [[NSParagraphStyle defaultParagraphStyle] mutableCopy];
	[txStyle setTabStops:[NSArray array]];
	[txStyle setDefaultTabInterval:(charWidth * tabWidth)];

	NSDictionary * userTxAttrs = [NSDictionary dictionaryWithObjectsAndKeys:	txFont, NSFontAttributeName,
																										[txStyle copy], NSParagraphStyleAttributeName,
																										nil];

	NSError * __autoreleasing error = nil;
	if (_textStorage == nil) {
		NSDictionary * options = [NSDictionary dictionaryWithObjectsAndKeys:	NSPlainTextDocumentType, NSDocumentTypeDocumentOption,
																									userTxAttrs, NSDefaultAttributesDocumentOption,
																									nil];
		_textStorage = [[NSTextStorage alloc] initWithURL:url options:options documentAttributes:NULL error:&error];
	} else {
		NSString * newContents = [[NSString alloc] initWithContentsOfURL:url usedEncoding:NULL error:&error];
		if (newContents) {

			[_textStorage.mutableString setString:newContents];
			[_textStorage addAttributes:userTxAttrs range:NSMakeRange(0, newContents.length)];
		}
	}

	[self.undoManager enableUndoRegistration];
	return error == NULL;
}


/* -----------------------------------------------------------------------------
	Write NewtonScript text to disk.
----------------------------------------------------------------------------- */

- (BOOL)writeToURL:(NSURL *)url ofType:(NSString *)typeName error:(NSError **)outError
{
	[_textStorage.string writeToURL:url atomically:NO encoding:NSUTF8StringEncoding error:outError];
}


/* -----------------------------------------------------------------------------
	Evaluate our NewtonScript.
----------------------------------------------------------------------------- */

- (Ref)build
{
//	always save before building -- there must be a better way to do this generically
	NSError * __autoreleasing err = nil;
	[self writeToURL:self.fileURL ofType:@"com.newton.script" error:&err];

	// compile errors must fail the build, so use the rethrowing variant;
	// the value of the final expression is returned so that a script marked
	// as the main layout can supply the application’s base view template
	return ParseFileOrThrow(self.fileURL.fileSystemRepresentation);
}


/* -----------------------------------------------------------------------------
	Export our NewtonScript.
	Text files are output verbatim, bracketed by:
	// Beginning of text file <fileName>
	// End of text file <fileName>
----------------------------------------------------------------------------- */

- (void)exportToText:(FILE *)fp error:(NSError * __autoreleasing *)outError
{
	const char * filename = self.fileURL.lastPathComponent.UTF8String;
	const char * sym = self.symbol.UTF8String;
	fprintf(fp, "// Beginning of text file %s\n", filename);

	// copy file
	char buf[BUFSIZ];
	size_t size;
	BOOL endsWithNewLine = NO;
	FILE * source = fopen(self.fileURL.fileSystemRepresentation, "rb");
	while ((size = fread(buf, 1, BUFSIZ, source)) != 0) {
		fwrite(buf, 1, size, fp);
		endsWithNewLine = (buf[size-1] == '\n');
	}
	fclose(source);

	if (!endsWithNewLine) {
		fputc('\n', fp);
	}
	fprintf(fp, "// End of text file %s\n\n", filename);
}

@end
